from django.urls import path

from historical_data import views

app_name = 'historical_data'

urlpatterns = [
    path('', views.dataset_list, name='list'),
    path('tambah/', views.dataset_create, name='create'),
    path('import/', views.dataset_import, name='import'),
    path('<int:pk>/hapus/', views.dataset_delete, name='delete'),
]
