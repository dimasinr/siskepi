from django.urls import path

from teachers import views

app_name = 'teachers'

urlpatterns = [
    path('', views.teacher_list, name='list'),
    path('tambah/', views.teacher_create, name='create'),
    path('<int:pk>/', views.teacher_detail, name='detail'),
    path('<int:pk>/edit/', views.teacher_edit, name='edit'),
    path('<int:pk>/toggle/', views.teacher_toggle_active, name='toggle_active'),
]
