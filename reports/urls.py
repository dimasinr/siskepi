from django.urls import path

from reports import views

app_name = 'reports'

urlpatterns = [
    path('', views.report_index, name='index'),
    path('export/<int:period_id>/pdf/', views.export_pdf, name='export_pdf'),
    path('export/<int:period_id>/excel/', views.export_excel, name='export_excel'),
]
