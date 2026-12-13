from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('upload/', views.upload_signal, name='upload_signal'),
    path('record/<int:pk>/', views.record_detail, name='record_detail'),
    path('record/<int:pk>/delete/', views.delete_record, name='delete_record'),
]