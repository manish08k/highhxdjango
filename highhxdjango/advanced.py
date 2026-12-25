import time, math, hashlib, traceback, os, shutil
from collections import Counter
from django.http import JsonResponse
from django.contrib.admin.views.decorators import staff_member_required
from django.views.decorators.http import require_GET
from django.views.decorators.cache import never_cache
from . import history
from .conf import option

def summarize(rows):
    times=sorted(r['ms'] for r in rows); n=len(times)
    threshold=option('APDEX_MS',300)
    return {'count':n, 'mean_ms':sum(times)/max(1,n), **{f'p{p}_ms':times[math.ceil(n*p/100)-1] if n else 0 for p in (50,90,95,99)}, 'apdex':sum(1 if t<=threshold else .5 if t<=4*threshold else 0 for t in times)/max(1,n), 'statuses':dict(Counter(r['status'] for r in rows))}

@require_GET
@never_cache
@staff_member_required
def explorer(request):
    try:
        end=float(request.GET.get('end',time.time())); start=float(request.GET.get('start',end-3600)); page=max(1,int(request.GET.get('page',1)))
        if not math.isfinite(start) or not math.isfinite(end) or start>end: raise ValueError()
    except ValueError: return JsonResponse({'error':'Invalid filters'},status=400)
    rows=[r for r in history.read(start,end) if r['kind']=='request']; q=request.GET.get('q','').lower(); status=request.GET.get('status','')
    rows=[r for r in rows if q in (r['endpoint']+' '+r['id']).lower() and (not status or str(r['status'])==status)]
    return JsonResponse({'summary':summarize(rows),'requests':rows[(page-1)*50:page*50],'page':page,'pages':math.ceil(len(rows)/50),'requests_per_second':len(rows)/max(1,end-start),'error_groups':dict(Counter(r['error'] for r in rows if r.get('error'))),'rate_limited':sum(r['status']==429 for r in rows)})

@require_GET
@never_cache
@staff_member_required
def system(request):
    disk=shutil.disk_usage('.')
    data={'pid':os.getpid(),'disk':{'total':disk.total,'used':disk.used},'cpu_count':os.cpu_count()}
    try:
        import psutil
        data.update(cpu_percent=psutil.cpu_percent(),memory=dict(psutil.virtual_memory()._asdict()),process_rss=psutil.Process().memory_info().rss)
    except ImportError: data['optional_dependency']='Install psutil for CPU and memory metrics'
    return JsonResponse(data)
