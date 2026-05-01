from django.urls import path, re_path

from . import views

app_name = 'notifications'

urlpatterns = [
    path('', views.notification_list, name='list'),
    path('mark-all-read/', views.mark_all_as_read, name='mark_all_read'),
    path('<int:notification_id>/mark-read/', views.mark_as_read, name='mark_read'),
    path('<int:notification_id>/delete/', views.delete_notification, name='delete'),
    path('<int:notification_id>/go/', views.notification_detail_redirect, name='go'),
]
