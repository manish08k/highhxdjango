import json, logging, urllib.request
from urllib.parse import urlsplit
from concurrent.futures import ThreadPoolExecutor
from threading import BoundedSemaphore
from django.core.cache import caches
from .conf import option
from . import history
pool = ThreadPoolExecutor(max_workers=2)
slots = BoundedSemaphore(16)
logger = logging.getLogger(__name__)
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs): return None

def notify(payload):
    url = option('WEBHOOK_URL')
    if not url or urlsplit(url).scheme != 'https' or not slots.acquire(False): return
    try:
        if not caches[option('CACHE_ALIAS','default')].add('highhxdjango:alert',1,timeout=60):
            slots.release(); return
        def send():
            outcome = "failed"
            try:
                req = urllib.request.Request(url, json.dumps(payload).encode(), {'Content-Type':'application/json'}, method='POST')
                with urllib.request.build_opener(NoRedirect()).open(req, timeout=3): outcome = "delivered"
            except Exception: logger.warning('Insights webhook failed')
            finally:
                try: history.record({"kind":"alert","outcome":outcome,"event":payload.get("event")})
                except Exception: logger.warning("Alert history unavailable")
                slots.release()
        pool.submit(send)
    except Exception:
        slots.release()
