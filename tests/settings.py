import tempfile
from pathlib import Path
BASE_DIR = Path(tempfile.mkdtemp(prefix='highhxdjango-tests-'))
SECRET_KEY = 'isolated-test-only'
ROOT_URLCONF = 'tests.urls'
ALLOWED_HOSTS = ['testserver']
INSTALLED_APPS = ['django.contrib.admin','django.contrib.auth','django.contrib.contenttypes','django.contrib.sessions','django.contrib.messages','django.contrib.staticfiles','highhxdjango']
MIDDLEWARE = ['django.contrib.sessions.middleware.SessionMiddleware','django.middleware.common.CommonMiddleware','django.middleware.csrf.CsrfViewMiddleware','django.contrib.auth.middleware.AuthenticationMiddleware','django.contrib.messages.middleware.MessageMiddleware','highhxdjango.telemetry.TraceMiddleware','highhxdjango.middleware.RequestInsightsMiddleware']
DATABASES = {'default': {'ENGINE':'django.db.backends.sqlite3','NAME':':memory:'}}
TEMPLATES = [{'BACKEND':'django.template.backends.django.DjangoTemplates','APP_DIRS':True,'OPTIONS':{'context_processors':['django.template.context_processors.request','django.contrib.auth.context_processors.auth','django.contrib.messages.context_processors.messages']}}]
STATIC_URL = '/static/'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
HIGHHXDJANGO = {'RATE_LIMIT':0}
