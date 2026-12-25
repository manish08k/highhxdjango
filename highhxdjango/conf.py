from django.conf import settings
import time
from threading import Lock
_cached = {}; _expires = 0; _source = None; _lock = Lock()
def option(key, default=None):
    global _cached, _expires, _source
    config = getattr(settings, 'HIGHHXDJANGO', {})
    if not config.get('EDITABLE_SETTINGS', False):
        return config.get(key, default)
    from .runtime import LIMITS, read_settings
    if key in LIMITS:
        with _lock:
            if _source is not config or time.monotonic() > _expires:
                try: _cached = read_settings()
                except Exception: _cached = {}
                _source = config
                _expires = time.monotonic() + 2
            if key in _cached: return _cached[key]
    return config.get(key, default)
