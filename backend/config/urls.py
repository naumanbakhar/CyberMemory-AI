from django.contrib import admin
from django.urls import path
from core import views
urlpatterns=[path('admin/',admin.site.urls),path('api/session/',views.session),path('api/login/',views.login_view),path('api/logout/',views.logout_view),path('api/dashboard/',views.dashboard),path('api/incidents/',views.incidents),path('api/incidents/<int:pk>/',views.incident),path('api/incidents/<int:pk>/feedback/',views.feedback),path('api/ingest/',views.ingest),path('api/demo/',views.demo),path('api/models/',views.models_info),path('api/train/',views.train),path('api/report/',views.report)]
