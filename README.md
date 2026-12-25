# HIGHHX Django

**Request analytics, performance monitoring and operational visibility for Django applications.**

[![PyPI](https://img.shields.io/pypi/v/highhxdjango)](https://pypi.org/project/highhxdjango/) ![Python](https://img.shields.io/badge/Python-3.10%2B-blue) ![Django](https://img.shields.io/badge/Django-5.2%2B-green)

HIGHHX Django adds a staff-only observability console to your existing Django project. Monitor incoming requests, investigate slow endpoints and database queries, inspect exceptions, and track infrastructure from one interface. It does not replace your application or require a separate dashboard server.

## Dashboard preview

![Monitoring dashboard showing request traffic, latency percentiles and HTTP response charts](https://raw.githubusercontent.com/manish08k/highhxdjango/main/docs/dashboard.png)

*Actual local load-test screenshot from the earlier Request Insights v8 interface, the predecessor to HIGHHX Django. The displayed 23,838 requests are local test traffic, not a production benchmark.*

## Features

| Module | What you can inspect |
| --- | --- |
| Overview | Request counts, mean latency, P95, errors, recent throughput and time-series charts |
| Requests | Recorded requests, endpoint performance and HTTP status codes |
| Traces | Recorded trace identifiers and associated events |
| Database | SQL fingerprints and slow-query information |
| Exceptions | Recorded exception classes and diagnostic metadata |
| Infrastructure | CPU, memory and disk metrics; historical samples with the sampler |
| Redis | Optional Redis integration and shared event history |
| Celery | Optional task lifecycle events |
| Service map | Relationships inferred from recorded trace data |
| Health | Database and cache connectivity checks |
| Security | Operational security and rate-limit information |
| Alerts | Optional best-effort error webhooks |
| Reports | Historical data and CSV/JSON exports |
| Settings | Configuration inspection and optional superuser editing |

## Quick start

### 1. Install

```bash
pip install highhxdjango
```

Requires Python 3.10 or newer and Django 5.2 or newer, below Django 7. Use a Python version supported by your chosen Django release.

### 2. Configure your existing Django project

Append to `settings.py`:

```python
INSTALLED_APPS += ['highhxdjango.apps.HighhxDjangoConfig']
MIDDLEWARE += [
    'highhxdjango.telemetry.TraceMiddleware',
    'highhxdjango.middleware.RequestInsightsMiddleware',
]
HIGHHXDJANGO = {
    'RATE_LIMIT': 0,
    'MONITOR_PREFIX': '/insights/',
    'HISTORY_PATH': BASE_DIR / 'highhxdjango-history.sqlite3',
    'RETENTION_SECONDS': 604800,
    'HISTORY_MAX_EVENTS': 100000,
    'EDITABLE_SETTINGS': False,
}
```

Keep Django authentication, sessions, admin and app template discovery enabled. The middleware observes requests passing through it; place it appropriately for the middleware you want to measure.

### 3. Register the dashboard

Append to your project `urls.py`:

```python
from django.urls import include, path
urlpatterns += [path('insights/', include('highhxdjango.urls'))]
```

### 4. Open the console

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

If you already have a staff account, skip creating another one. Sign in through your existing Django admin at `/admin/`, then open **http://127.0.0.1:8000/insights/**. Visit your normal application pages or call your existing API endpoints to populate the dashboard. No synthetic records are required. No package-specific migrations are needed.

## How it works

Incoming application requests pass through tracing and monitoring middleware. Recorded events are stored in a bounded history backend and aggregated for the staff console. The dashboard reads this history to show traffic, response codes and latency distributions. Infrastructure sampling and optional task hooks add further operational context.

## Configuration reference

| Setting | Purpose |
| --- | --- |
| `MONITOR_PREFIX` | Monitoring URL prefix; match your URL configuration |
| `HISTORY_PATH` | Private writable SQLite history file |
| `RETENTION_SECONDS` | History retention window in seconds |
| `HISTORY_MAX_EVENTS` | Maximum retained event count |
| `PROJECT_ID` | Project identifier for shared Redis history |
| `REDIS_URL` | Optional authenticated Redis connection URL |
| `RATE_LIMIT` | Opt-in request limit; zero disables it |
| `RATE_WINDOW` | Rate-limit window |
| `RATE_PATH_LIMITS` | Per-path rate-limit overrides |
| `CACHE_ALIAS` | Django cache alias for rate limiting |
| `RATE_FAIL_CLOSED` | Rate-limit cache failure policy |
| `SLOW_SQL_MS` | Slow-query threshold in milliseconds |
| `EDITABLE_SETTINGS` | Enable numeric configuration edits by superusers |
| `RUNTIME_PATH` | Local runtime settings database path |
| `WEBHOOK_URL` | Optional trusted HTTPS error notification destination |
| `CELERY_ENABLED` | Indicates Celery integration is configured |

## Optional integrations

### Redis

```bash
pip install 'highhxdjango[redis]'
```

Set `REDIS_URL` and `PROJECT_ID` in `HIGHHXDJANGO` to use shared history. Keep credentials in environment variables and use a private authenticated Redis service. Configure Django's shared cache separately if distributed rate limiting is needed.

### Celery

```bash
pip install 'highhxdjango[celery]'
```

Import `highhxdjango.celery_hooks` in producer and worker applications and set `CELERY_ENABLED` to `True`. Task events are collected through the integration hooks. For outgoing HTTP calls, propagate the value returned by `highhxdjango.telemetry.traceparent()` in the `traceparent` header.

### Historical infrastructure monitoring

```bash
python manage.py insights_sample
```

Run one sampler per host under a process supervisor. It collects system metrics every five seconds.

## Monitoring endpoints

With the default `/insights/` mount:

| URL | Purpose |
| --- | --- |
| `/insights/` | Dashboard |
| `/insights/ui/requests/` | Request console |
| `/insights/ui/infrastructure/` | Infrastructure console |
| `/insights/stats/` | Process statistics |
| `/insights/health/` | Health checks |
| `/insights/metrics/` | Prometheus-format counters |
| `/insights/history/` | Historical analytics |
| `/insights/export/?format=csv` | CSV export |
| `/insights/api/analytics/` | Time-series analytics |

## Deployment and security

Keep monitoring endpoints restricted to authorized staff. Use HTTPS, private history storage, appropriate retention and trusted proxy configuration. SQL parameters and request bodies are not intentionally collected, but operational metadata can still be sensitive. Review access and performance before enabling monitoring on a production workload. This package is currently beta; detailed operational behavior is documented in `docs/operations.md` in the source distribution.

## Troubleshooting

- **404:** Confirm that the dashboard URL is registered and matches `MONITOR_PREFIX`.
- **Login redirect:** Sign in using an authorized staff account and ensure Django admin authentication is configured.
- **Empty charts:** Generate requests against your application, check the selected time range and ensure the history directory is writable.
- **Missing infrastructure history:** Start the infrastructure sampler.
- **Missing task events:** Verify the Celery hooks are imported in producers and workers.

## Upgrade

```bash
pip install --upgrade highhxdjango
```

Review configuration and back up history before upgrading. Existing history from older package names is not migrated automatically.

**Package:** [highhxdjango on PyPI](https://pypi.org/project/highhxdjango/)
