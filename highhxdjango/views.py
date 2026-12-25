from django.http import JsonResponse, HttpResponse
from django.db import connections
from django.core.cache import caches
from django.views.decorators.http import require_GET
from django.views.decorators.cache import never_cache
from django.contrib.admin.views.decorators import staff_member_required
from django.utils.html import escape
from .core import metrics
from .conf import option
import time, uuid

@require_GET
@never_cache
@staff_member_required
def stats(request): return JsonResponse(metrics.snapshot())

@require_GET
@never_cache
@staff_member_required
def health(request):
    checks = {}
    for alias in connections:
        start = time.perf_counter()
        try:
            with connections[alias].cursor() as cursor: cursor.execute('SELECT 1'); cursor.fetchone()
            checks['db:'+alias] = {'ok':True,'ms':round((time.perf_counter()-start)*1000,2)}
        except Exception: checks['db:'+alias] = {'ok':False}
    try:
        cache = caches[option('CACHE_ALIAS','default')]; key = 'highhxdjango:health:'+uuid.uuid4().hex
        start = time.perf_counter(); cache.set(key,1,10); ok = cache.get(key)==1; cache.delete(key)
        checks['cache'] = {'ok':ok,'backend':type(cache).__name__,'ms':round((time.perf_counter()-start)*1000,2)}
    except Exception: checks['cache'] = {'ok':False}
    redis_url = option('REDIS_URL')
    if redis_url:
        try:
            import redis
            with redis.Redis.from_url(redis_url,socket_timeout=2,socket_connect_timeout=2) as client:
                info = client.info(); checks['redis'] = {'ok':bool(client.ping()), **{k:info.get(k) for k in ('used_memory','connected_clients','keyspace_hits','keyspace_misses')}}
        except Exception: checks['redis'] = {'ok':False}
    ok = all(x['ok'] for x in checks.values())
    return JsonResponse({'ok':ok,'checks':checks},status=200 if ok else 503)

@require_GET
@never_cache
@staff_member_required
def prometheus(request):
    s=metrics.snapshot(); lines=['# TYPE insights_requests_total counter']
    lines += [f'insights_requests_total{{status="{k}"}} {v}' for k,v in s['statuses'].items()]
    lines += ['# TYPE insights_request_duration_seconds_sum counter',f'insights_request_duration_seconds_sum {s["latency_sum"]}', '# TYPE insights_request_duration_seconds_count counter',f'insights_request_duration_seconds_count {s["requests"]}', '# TYPE insights_slow_queries_total counter',f'insights_slow_queries_total {s["slow_queries"]}']
    return HttpResponse('\n'.join(lines)+'\n',content_type='text/plain; version=0.0.4')

from . import history
from collections import Counter, defaultdict
import csv, math
from django.shortcuts import render

def selected(request):
    end=float(request.GET.get('end',time.time())); start=float(request.GET.get('start',end-3600))
    if not math.isfinite(start) or not math.isfinite(end) or start>end: raise ValueError('Invalid range')
    return history.read(start,end)

@require_GET
@never_cache
@staff_member_required
def historical(request):
    try: rows=selected(request)
    except ValueError: return JsonResponse({'error':'Invalid range'},status=400)
    events=[r for r in rows if r['kind']=='request']; endpoints=defaultdict(list); buckets=defaultdict(list)
    for r in events:
        endpoints[r['endpoint']].append(r); buckets[int(r['ts']//60)*60].append(r)
    def summary(rs):
        times=sorted(r['ms'] for r in rs); n=len(times)
        return {'count':n,'mean_ms':round(sum(times)/n,3) if n else 0,'p95_ms':round(times[math.ceil(n*.95)-1],3) if n else 0,'errors':sum(r['status']>=500 for r in rs)}
    return JsonResponse({'total':summary(events),'statuses':dict(Counter(r['status'] for r in events)), 'endpoints':{k:summary(v) for k,v in endpoints.items()},'series':[dict(ts=k,**summary(v)) for k,v in sorted(buckets.items())], 'exceptions':[r for r in events if r.get('error')][:100], 'slow_queries':[r for r in events if r.get('slow')][:100], 'alerts':[r for r in rows if r['kind']=='alert'][:100]})

@require_GET
@never_cache
@staff_member_required
def export(request):
    try: rows=selected(request)
    except ValueError: return JsonResponse({'error':'Invalid range'},status=400)
    if request.GET.get('format')=='csv':
        response=HttpResponse(content_type='text/csv'); response['Content-Disposition']='attachment; filename="insights.csv"'
        fields=['ts','kind','endpoint','status','ms','slow','error','id','outcome']; writer=csv.DictWriter(response,fieldnames=fields,extrasaction='ignore'); writer.writeheader()
        for row in rows:
            writer.writerow({k:("'"+v if isinstance(v,str) and v.startswith(('=','+','-','@','\t','\r')) else v) for k,v in row.items()})
        return response
    response=JsonResponse(rows,safe=False); response['Content-Disposition']='attachment; filename="insights.json"'; return response

@require_GET
@never_cache
@staff_member_required
def dashboard(request):
    return render(request,'highhxdjango/dashboard.html')
