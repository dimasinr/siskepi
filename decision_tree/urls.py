from django.urls import path

from decision_tree import views

app_name = 'decision_tree'

urlpatterns = [
    path('', views.model_index, name='index'),
    path('train/', views.model_train, name='train'),
]
