from django.urls import path
from . import views

app_name = 'jobs'

urlpatterns = [
    # Jobs
    path('', views.JobListCreateView.as_view(), name='job-list-create'),
    path('<int:pk>/', views.JobDetailView.as_view(), name='job-detail'),
    
    # Job Tasks
    path('<int:job_id>/tasks/', views.JobTaskListCreateView.as_view(), name='job-task-list-create'),
    path('tasks/<int:pk>/', views.JobTaskDetailView.as_view(), name='job-task-detail'),
    path('tasks/<int:task_id>/status/', views.update_task_status, name='update-task-status'),
    
    # Dashboard and Analytics
    path('technician-dashboard/', views.technician_dashboard, name='technician-dashboard'),
    path('analytics/', views.job_analytics, name='job-analytics'),
]
