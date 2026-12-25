import hashlib, logging, time, uuid, traceback
from collections import Counter
from contextlib import ExitStack
from django.core.cache import caches
from django.db import connections
from django.http import JsonResponse
from .conf import option
from .core import metrics
from . import history
from .alerts import notify
logger = logging.getLogger(__name__)

class RequestInsightsMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
    def __call__(self, request):
        if request.path.startswith(option('MONITOR_PREFIX', '/insights/')):
            return self.get_response(request)
        start = time.perf_counter()
        request.insights_id = uuid.uuid4().hex
        request.insights_error = None
        slow = 0
        queries = []
        def query(execute, sql, params, many, context):
            nonlocal slow
            before = time.perf_counter()
            try:
                return execute(sql, params, many, context)
            finally:
                duration = (time.perf_counter()-before)*1000
                if len(queries)<100:
                    queries.append({'operation':sql.split()[0].upper() if sql.split() else 'UNKNOWN','fingerprint':hashlib.sha256(sql.encode()).hexdigest()[:16],'ms':round(duration,3),'offset_ms':(before-start)*1000})
                if duration >= option('SLOW_SQL_MS', 100):
                    slow += 1

        limit = option('RATE_LIMIT', 0)
        scope = 'application'
        for prefix, configured in sorted(option('RATE_PATH_LIMITS', {}).items(), key=lambda item: -len(item[0])):
            if request.path.startswith(prefix):
                scope, limit = prefix, configured
                break
        response = None
        if limit:
            window = max(1, option('RATE_WINDOW', 60))
            identity = request.META.get('REMOTE_ADDR', 'unknown')
            key = 'highhxdjango:rate:v3:' + hashlib.sha256((scope + ':' + identity).encode()).hexdigest() + ':' + str(int(time.time())//window)
            try:
                cache = caches[option('CACHE_ALIAS', 'default')]
                if cache.add(key, 1, timeout=window+1):
                    count = 1
                else:
                    try: count = cache.incr(key)
                    except ValueError: cache.add(key, 1, timeout=window+1); count = 1
                if count > limit:
                    response = JsonResponse({'error':'rate limit exceeded'}, status=429)
                    response['Retry-After'] = str(window - int(time.time()) % window)
            except Exception:
                logger.warning('Rate limiter unavailable')
                if option('RATE_FAIL_CLOSED', True):
                    response = JsonResponse({'error':'rate limiter unavailable'}, status=503)
        if response is None:
            with ExitStack() as stack:
                for connection in connections.all():
                    stack.enter_context(connection.execute_wrapper(query))
                response = self.get_response(request)
        elapsed = time.perf_counter()-start
        status = response.status_code
        metrics.record(status, elapsed, slow, request.insights_error)
        try:
            match = getattr(request, 'resolver_match', None)
            history.record({'kind':'request','trace_id':getattr(request,'insights_trace',(None,None,None))[0],'span_id':getattr(request,'insights_trace',(None,None,None))[1],'parent_span_id':getattr(request,'insights_trace',(None,None,None))[2],'endpoint':(match.route or '/') if match is not None else '(unresolved)','status':status,'ms':elapsed*1000,'slow':slow,'queries':queries,'duplicate_queries':dict((k,v) for k,v in Counter(q['fingerprint'] for q in queries).items() if v>1),'stack':getattr(request,'insights_stack',[]),'error':request.insights_error,'id':request.insights_id})
        except Exception:
            logger.exception('Insights history unavailable')
        response['X-Request-ID'] = request.insights_id
        response['Server-Timing'] = f'app;dur={elapsed*1000:.2f}'
        logger.debug('request completed', extra={'request_id':request.insights_id,'status':status,'duration_ms':elapsed*1000,'slow_queries':slow})
        if status >= 500:
            notify({'event':'server_error','status':status,'request_id':request.insights_id})
        return response
    def process_exception(self, request, exception):
        request.insights_error = type(exception).__name__
        request.insights_stack = [{"function":f.name,"line":f.lineno} for f in traceback.extract_tb(exception.__traceback__)[-30:]]
