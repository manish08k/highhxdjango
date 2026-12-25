from django.contrib import admin
from django.urls import include, path
from django.http import HttpResponse
urlpatterns = [path('',lambda request: HttpResponse('OK')),path('admin/',admin.site.urls),path('insights/',include('highhxdjango.urls'))]
