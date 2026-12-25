import re,secrets,time,logging
from contextvars import ContextVar
from . import history
context=ContextVar('insights_trace',default=None)
def incoming(value):
    if re.fullmatch(r'00-[0-9a-f]{32}-[0-9a-f]{16}-[0-9a-f]{2}',value or ''):
        _,trace,parent,flags=value.split('-')
        if int(trace,16) and int(parent,16): return trace,parent
    return secrets.token_hex(16),None
def traceparent():
    c=context.get(); return f'00-{c[0]}-{c[1]}-01' if c else None
class TraceMiddleware:
    def __init__(self,get_response): self.get_response=get_response
    def __call__(self,request):
        trace,parent=incoming(request.headers.get('traceparent')); span=secrets.token_hex(8); request.insights_trace=(trace,span,parent); token=context.set((trace,span))
        try:
            response=self.get_response(request); response['traceparent']=traceparent(); return response
        finally: context.reset(token)
def sample_system():
    import psutil
    history.record({'kind':'system','cpu':psutil.cpu_percent(interval=.2),'ram':psutil.virtual_memory().percent,'disk':psutil.disk_usage('/').percent})
