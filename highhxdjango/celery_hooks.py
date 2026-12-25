"""Import in the Celery worker application to enable task event capture."""
import time, logging
from celery.signals import task_prerun, task_postrun
from . import history
@task_prerun.connect
def start(task=None, **kwargs):
    task.request.insights_started=time.monotonic()
    trace,parent=incoming((task.request.headers or {}).get("traceparent")); span=secrets.token_hex(8)
    task.request.insights_trace=(trace,span,parent)
    task.request.insights_token=context.set((trace,span))
@task_postrun.connect
def finish(task=None, task_id=None, state=None, **kwargs):
    started=getattr(task.request,'insights_started',None)
    if started is not None:
        try: history.record({'kind':'task','trace_id':task.request.insights_trace[0],'span_id':task.request.insights_trace[1],'parent_span_id':task.request.insights_trace[2],'id':task_id,'task':task.name,'state':state,'ms':(time.monotonic()-started)*1000})
        except Exception: logging.getLogger(__name__).exception('Task telemetry unavailable')
        finally: context.reset(task.request.insights_token)
from celery.signals import before_task_publish
from .telemetry import traceparent, incoming, context
import secrets
@before_task_publish.connect
def propagate(headers=None, **kwargs):
    if headers is not None and traceparent(): headers['traceparent']=traceparent()
