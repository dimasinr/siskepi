from django.urls import path

from scheduling import views

app_name = 'scheduling'

urlpatterns = [
    path('', views.generate_view, name='generate'),
    path('draft/<int:pk>/', views.preview_view, name='preview'),
    path('riwayat/', views.history_view, name='history'),
    path('riwayat/<int:pk>/', views.detail_view, name='detail'),
]
