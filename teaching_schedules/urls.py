from django.urls import path

from teaching_schedules import views

app_name = 'teaching_schedules'

urlpatterns = [
    path('', views.schedule_list, name='list'),
    path('tambah/', views.schedule_create, name='create'),
    path('<int:pk>/edit/', views.schedule_edit, name='edit'),
    path('<int:pk>/hapus/', views.schedule_delete, name='delete'),
]
