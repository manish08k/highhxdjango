from django.urls import path
from . import views, advanced
app_name='highhxdjango'
urlpatterns=[path("explorer/",advanced.explorer),path("system/",advanced.system),path('history/',views.historical),path('export/',views.export),path('',views.dashboard,name='dashboard'),path('stats/',views.stats,name='stats'),path('health/',views.health,name='health'),path('metrics/',views.prometheus,name='metrics')]
from . import console
urlpatterns += [path('api/config/',console.configuration),path('api/tasks/',console.tasks),path('ui/<slug:section>/',console.console)]
urlpatterns[4]=path('',console.console,name='dashboard')
from . import upgrade
urlpatterns += [path('api/analytics/',upgrade.analytics),path('api/settings/',upgrade.settings_api),path('api/trace/<str:trace_id>/',upgrade.trace)]
