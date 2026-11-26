from django.urls import path

from availability import views

app_name = 'availability'

urlpatterns = [
    path('', views.availability_list, name='list'),
    path('tambah/', views.availability_create, name='create'),
    path('<int:pk>/edit/', views.availability_edit, name='edit'),
    path('<int:pk>/hapus/', views.availability_delete, name='delete'),
]
