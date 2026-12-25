from django.shortcuts import render
from django.contrib.admin.views.decorators import staff_member_required
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from django.http import Http404, JsonResponse
from .conf import option
from . import history
import time
PAGES=['Overview','Requests','Traces','Database','Exceptions','Infrastructure','Redis','Celery','Security','Alerts','Reports','Settings','Service map','Health']
@require_GET
@never_cache
@staff_member_required
def console(request, section='overview'):
    if section not in [p.lower().replace(' ','-') for p in PAGES]: raise Http404()
    return render(request,'highhxdjango/console.html',{'section':section,'pages':[(p,p.lower().replace(' ','-')) for p in PAGES]})
@require_GET
@never_cache
@staff_member_required
def configuration(request):
    return JsonResponse({'project':str(option('PROJECT_ID','default')),'rate_limit':option('RATE_LIMIT',0),'retention_seconds':option('RETENTION_SECONDS',604800),'max_events':option('HISTORY_MAX_EVENTS',100000),'slow_sql_ms':option('SLOW_SQL_MS',100),'redis_configured':bool(option('REDIS_URL')),'webhook_configured':bool(option('WEBHOOK_URL'))})
@require_GET
@never_cache
@staff_member_required
def tasks(request):
    rows=[r for r in history.read(time.time()-86400) if r.get('kind')=='task']
    return JsonResponse({'configured':option('CELERY_ENABLED',False),'tasks':rows[:500]})
