import time, math, json, os, re, secrets
from collections import defaultdict, Counter
from django.http import JsonResponse
from django.contrib.admin.views.decorators import staff_member_required
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_protect
from . import history, advanced, views
from .conf import option

@staff_member_required
@never_cache
@require_http_methods(['GET'])
def analytics(request):
    try:
        end=float(request.GET.get('end',time.time())); start=float(request.GET.get('start',end-3600))
        if not math.isfinite(start+end) or not 0<end-start<=31*86400: raise ValueError()
    except ValueError: return JsonResponse({'error':'Invalid range'},status=400)
    step=max(1,math.ceil((end-start)/120)); bins=defaultdict(list); infra=defaultdict(list)
    rows=history.read(start,end); requests=[r for r in rows if r['kind']=='request']
    for r in requests: bins[int((r['ts']-start)//step)].append(r)
    for r in rows:
        if r['kind']=='system': infra[int((r['ts']-start)//step)].append(r)
    series=[]
    for i in range(math.ceil((end-start)/step)):
        rs=bins[i]; s=advanced.summarize(rs); counts=Counter(r['status']//100 for r in rs); samples=infra[i]
        series.append(dict(ts=start+i*step,count=len(rs),**{k:s[k] if rs else None for k in ['mean_ms','p50_ms','p90_ms','p95_ms','p99_ms']},**{f'http{k}':counts[k] for k in (2,3,4,5)},**{k:sum(r[k] for r in samples)/len(samples) if samples else None for k in ('cpu','ram','disk')}))
    now=time.time(); recent=history.read(now-10,now)
    return JsonResponse({'series':series,'step':step,'live_rps':sum(r['kind']=='request' for r in recent)/10,'summary':advanced.summarize(requests)})

@staff_member_required
@never_cache
@csrf_protect
@require_http_methods(['GET','POST'])
def settings_api(request):
    from .runtime import read_settings, write_settings, LIMITS
    if request.method=='POST':
        if not option('EDITABLE_SETTINGS', False) or not request.user.is_superuser: return JsonResponse({'error':'Superuser required'},status=403)
        try:
            data=json.loads(request.body); 
            if not isinstance(data,dict): raise ValueError()
            if not all(k in LIMITS and type(v) is int and LIMITS[k][0]<=v<=LIMITS[k][1] for k,v in data.items()): raise ValueError()
            write_settings(data)
        except (ValueError,TypeError,AssertionError): return JsonResponse({'error':'Invalid settings'},status=400)
    return JsonResponse({'values':{k:option(k,d) for k,(_,__,d) in LIMITS.items()},'editable':bool(option('EDITABLE_SETTINGS',False) and request.user.is_superuser)})

@staff_member_required
@never_cache
@require_http_methods(['GET'])
def trace(request, trace_id):
    if not re.fullmatch('[0-9a-f]{32}',trace_id): return JsonResponse({'error':'Invalid trace'},status=400)
    rows=[r for r in history.read(time.time()-604800) if r.get('trace_id')==trace_id]
    return JsonResponse({'spans':rows})
