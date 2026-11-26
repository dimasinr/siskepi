from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('accounts.urls')),
    path('guru/', include('teachers.urls')),
    path('jadwal-mengajar/', include('teaching_schedules.urls')),
    path('ketersediaan/', include('availability.urls')),
    path('dataset/', include('historical_data.urls')),
    path('model-c45/', include('decision_tree.urls')),
    path('jadwal-piket/', include('scheduling.urls')),
    path('laporan/', include('reports.urls')),
]
