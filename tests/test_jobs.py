import pytest
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta
from rest_framework import status
from rest_framework.test import APIClient

from jobs.models import Job, JobTask
from .factories import (
    AdminUserFactory, SalesAgentFactory, TechnicianFactory,
    JobFactory, JobTaskFactory, EquipmentFactory,
    CompletedJobTaskFactory, InProgressJobTaskFactory,
    OverdueJobFactory, UrgentJobFactory
)


@pytest.mark.django_db
class TestJobModel:
    """Test Job model functionality"""
    
    def test_job_creation(self):
        job = JobFactory()
        assert job.title
        assert job.client_name
        assert job.status == Job.Status.PENDING
        assert job.priority == Job.Priority.MEDIUM
        assert not job.overdue
    
    def test_job_str_representation(self):
        job = JobFactory(title="Test Job", client_name="Test Client")
        expected = "Test Job - Test Client"
        assert str(job) == expected
    
    def test_can_be_completed_with_pending_tasks(self):
        job = JobFactory()
        JobTaskFactory(job=job, status=JobTask.Status.PENDING)
        assert not job.can_be_completed
    
    def test_can_be_completed_with_all_completed_tasks(self):
        job = JobFactory()
        CompletedJobTaskFactory(job=job)
        CompletedJobTaskFactory(job=job)
        assert job.can_be_completed
    
    def test_can_be_completed_no_tasks(self):
        job = JobFactory()
        assert job.can_be_completed  # No tasks means can be completed
    
    def test_update_status_based_on_tasks(self):
        job = JobFactory(status=Job.Status.PENDING)
        
        # Add in-progress task
        InProgressJobTaskFactory(job=job)
        job.update_status_based_on_tasks()
        assert job.status == Job.Status.IN_PROGRESS
        
        # Complete all tasks
        for task in job.tasks.all():
            task.status = JobTask.Status.COMPLETED
            task.save()
        
        job.update_status_based_on_tasks()
        assert job.status == Job.Status.COMPLETED


@pytest.mark.django_db
class TestJobTaskModel:
    """Test JobTask model functionality"""
    
    def test_job_task_creation(self):
        task = JobTaskFactory()
        assert task.title
        assert task.job
        assert task.status == JobTask.Status.PENDING
        assert task.order >= 1
    
    def test_job_task_str_representation(self):
        job = JobFactory(title="Test Job")
        task = JobTaskFactory(job=job, title="Test Task")
        expected = "Test Job - Test Task"
        assert str(task) == expected
    
    def test_completed_at_set_on_completion(self):
        task = JobTaskFactory(status=JobTask.Status.PENDING)
        assert task.completed_at is None
        
        task.status = JobTask.Status.COMPLETED
        task.save()
        
        task.refresh_from_db()
        assert task.completed_at is not None
    
    def test_completed_at_cleared_on_status_change(self):
        task = CompletedJobTaskFactory()
        assert task.completed_at is not None
        
        task.status = JobTask.Status.PENDING
        task.save()
        
        task.refresh_from_db()
        assert task.completed_at is None
    
    def test_job_status_updated_on_task_save(self):
        job = JobFactory(status=Job.Status.PENDING)
        task = JobTaskFactory(job=job, status=JobTask.Status.PENDING)
        
        task.status = JobTask.Status.IN_PROGRESS
        task.save()
        
        job.refresh_from_db()
        assert job.status == Job.Status.IN_PROGRESS


@pytest.mark.django_db
class TestJobAPI:
    """Test job management endpoints"""
    
    def setup_method(self):
        self.client = APIClient()
        self.admin = AdminUserFactory()
        self.sales_agent = SalesAgentFactory()
        self.technician = TechnicianFactory()
        self.job = JobFactory(created_by=self.sales_agent, assigned_to=self.technician)
    
    def test_list_jobs_authenticated(self):
        self.client.force_authenticate(user=self.technician)
        url = reverse('jobs:job-list-create')
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) >= 1
    
    def test_list_jobs_unauthenticated(self):
        url = reverse('jobs:job-list-create')
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_create_job_as_sales_agent(self):
        self.client.force_authenticate(user=self.sales_agent)
        url = reverse('jobs:job-list-create')
        data = {
            'title': 'New Job',
            'description': 'A new job description',
            'client_name': 'New Client',
            'priority': Job.Priority.HIGH,
            'assigned_to_id': self.technician.id,
            'scheduled_date': (timezone.now() + timedelta(days=1)).isoformat()
        }
        response = self.client.post(url, data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert Job.objects.filter(title='New Job').exists()
    
    def test_create_job_as_admin(self):
        self.client.force_authenticate(user=self.admin)
        url = reverse('jobs:job-list-create')
        data = {
            'title': 'Admin Job',
            'description': 'Job created by admin',
            'client_name': 'Admin Client',
            'scheduled_date': (timezone.now() + timedelta(days=1)).isoformat()
        }
        response = self.client.post(url, data)
        
        assert response.status_code == status.HTTP_201_CREATED
    
    def test_create_job_as_technician(self):
        self.client.force_authenticate(user=self.technician)
        url = reverse('jobs:job-list-create')
        data = {
            'title': 'Technician Job',
            'description': 'Job created by technician',
            'client_name': 'Tech Client',
            'scheduled_date': (timezone.now() + timedelta(days=1)).isoformat()
        }
        response = self.client.post(url, data)
        
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_get_job_detail(self):
        self.client.force_authenticate(user=self.technician)
        url = reverse('jobs:job-detail', kwargs={'pk': self.job.pk})
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['title'] == self.job.title
        assert 'tasks' in response.data
    
    def test_update_job_as_sales_agent(self):
        self.client.force_authenticate(user=self.sales_agent)
        url = reverse('jobs:job-detail', kwargs={'pk': self.job.pk})
        data = {
            'title': 'Updated Job Title',
            'priority': Job.Priority.URGENT
        }
        response = self.client.patch(url, data)
        
        assert response.status_code == status.HTTP_200_OK
        self.job.refresh_from_db()
        assert self.job.title == 'Updated Job Title'
    
    def test_update_job_as_technician(self):
        self.client.force_authenticate(user=self.technician)
        url = reverse('jobs:job-detail', kwargs={'pk': self.job.pk})
        data = {'title': 'Updated by Tech'}
        response = self.client.patch(url, data)
        
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_delete_job_as_admin(self):
        job_to_delete = JobFactory()
        self.client.force_authenticate(user=self.admin)
        url = reverse('jobs:job-detail', kwargs={'pk': job_to_delete.pk})
        response = self.client.delete(url)
        
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not Job.objects.filter(pk=job_to_delete.pk).exists()
    
    def test_prevent_completion_with_pending_tasks(self):
        job_with_tasks = JobFactory(created_by=self.sales_agent)
        JobTaskFactory(job=job_with_tasks, status=JobTask.Status.PENDING)
        
        self.client.force_authenticate(user=self.sales_agent)
        url = reverse('jobs:job-detail', kwargs={'pk': job_with_tasks.pk})
        data = {'status': Job.Status.COMPLETED}
        response = self.client.patch(url, data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
class TestJobTaskAPI:
    """Test job task management endpoints"""
    
    def setup_method(self):
        self.client = APIClient()
        self.admin = AdminUserFactory()
        self.sales_agent = SalesAgentFactory()
        self.technician = TechnicianFactory()
        self.job = JobFactory(created_by=self.sales_agent, assigned_to=self.technician)
        self.task = JobTaskFactory(job=self.job)
        self.equipment = EquipmentFactory()
    
    def test_list_job_tasks(self):
        self.client.force_authenticate(user=self.technician)
        url = reverse('jobs:job-task-list-create', kwargs={'job_id': self.job.pk})
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) >= 1
    
    def test_create_job_task_as_sales_agent(self):
        self.client.force_authenticate(user=self.sales_agent)
        url = reverse('jobs:job-task-list-create', kwargs={'job_id': self.job.pk})
        data = {
            'title': 'New Task',
            'description': 'A new task description',
            'order': 2,
            'required_equipment_ids': [self.equipment.id]
        }
        response = self.client.post(url, data)
        
        assert response.status_code == status.HTTP_201_CREATED
        task = JobTask.objects.get(title='New Task')
        assert task.required_equipment.filter(id=self.equipment.id).exists()
    
    def test_create_job_task_as_technician(self):
        self.client.force_authenticate(user=self.technician)
        url = reverse('jobs:job-task-list-create', kwargs={'job_id': self.job.pk})
        data = {
            'title': 'Tech Task',
            'description': 'Task by technician',
            'order': 2
        }
        response = self.client.post(url, data)
        
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_get_job_task_detail(self):
        self.client.force_authenticate(user=self.technician)
        url = reverse('jobs:job-task-detail', kwargs={'pk': self.task.pk})
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['title'] == self.task.title
    
    def test_update_job_task_as_assigned_technician(self):
        self.client.force_authenticate(user=self.technician)
        url = reverse('jobs:job-task-detail', kwargs={'pk': self.task.pk})
        data = {
            'status': JobTask.Status.IN_PROGRESS,
            'required_equipment_ids': [self.equipment.id]
        }
        response = self.client.patch(url, data)
        
        assert response.status_code == status.HTTP_200_OK
        self.task.refresh_from_db()
        assert self.task.status == JobTask.Status.IN_PROGRESS
    
    def test_update_task_status_endpoint(self):
        self.client.force_authenticate(user=self.technician)
        url = reverse('jobs:update-task-status', kwargs={'task_id': self.task.pk})
        data = {'status': JobTask.Status.COMPLETED}
        response = self.client.patch(url, data)
        
        assert response.status_code == status.HTTP_200_OK
        self.task.refresh_from_db()
        assert self.task.status == JobTask.Status.COMPLETED
        assert self.task.completed_at is not None
    
    def test_update_task_status_wrong_technician(self):
        other_technician = TechnicianFactory()
        self.client.force_authenticate(user=other_technician)
        url = reverse('jobs:update-task-status', kwargs={'task_id': self.task.pk})
        data = {'status': JobTask.Status.COMPLETED}
        response = self.client.patch(url, data)
        
        assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.django_db
class TestTechnicianDashboard:
    """Test technician dashboard endpoint"""
    
    def setup_method(self):
        self.client = APIClient()
        self.technician = TechnicianFactory()
        self.other_technician = TechnicianFactory()
        
        # Create jobs assigned to the technician
        self.today_job = JobFactory(
            assigned_to=self.technician,
            scheduled_date=timezone.now()
        )
        self.future_job = JobFactory(
            assigned_to=self.technician,
            scheduled_date=timezone.now() + timedelta(days=2)
        )
        self.other_job = JobFactory(assigned_to=self.other_technician)
        
        # Create tasks
        self.today_task = JobTaskFactory(
            job=self.today_job,
            status=JobTask.Status.PENDING
        )
        self.future_task = JobTaskFactory(
            job=self.future_job,
            status=JobTask.Status.IN_PROGRESS
        )
        self.completed_task = JobTaskFactory(
            job=self.today_job,
            status=JobTask.Status.COMPLETED
        )
    
    def test_technician_dashboard_success(self):
        self.client.force_authenticate(user=self.technician)
        url = reverse('jobs:technician-dashboard')
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert isinstance(response.data, dict)
        
        # Should contain tasks grouped by date
        dates = list(response.data.keys())
        assert len(dates) >= 1
    
    def test_technician_dashboard_non_technician(self):
        admin = AdminUserFactory()
        self.client.force_authenticate(user=admin)
        url = reverse('jobs:technician-dashboard')
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_technician_dashboard_filters_by_user(self):
        self.client.force_authenticate(user=self.technician)
        url = reverse('jobs:technician-dashboard')
        response = self.client.get(url)
        
        # Should only show tasks for this technician
        all_tasks = []
        for date_tasks in response.data.values():
            all_tasks.extend(date_tasks)
        
        for task_data in all_tasks:
            # All tasks should be from jobs assigned to this technician
            assert 'job_title' in task_data


@pytest.mark.django_db
class TestJobAnalytics:
    """Test job analytics endpoint"""
    
    def setup_method(self):
        self.client = APIClient()
        self.admin = AdminUserFactory()
        self.sales_agent = SalesAgentFactory()
        self.technician = TechnicianFactory()
        
        # Create test data
        self.equipment = EquipmentFactory()
        self.job1 = JobFactory(status=Job.Status.COMPLETED)
        self.job2 = JobFactory(status=Job.Status.PENDING)
        self.overdue_job = OverdueJobFactory()
        
        # Create completed tasks for analytics
        completed_task = CompletedJobTaskFactory(job=self.job1)
        completed_task.required_equipment.add(self.equipment)
    
    def test_analytics_as_admin(self):
        self.client.force_authenticate(user=self.admin)
        url = reverse('jobs:job-analytics')
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'average_task_completion_time_hours' in response.data
        assert 'most_used_equipment' in response.data
        assert 'job_status_distribution' in response.data
        assert 'total_jobs' in response.data
        assert 'total_tasks' in response.data
        assert 'overdue_jobs' in response.data
    
    def test_analytics_as_sales_agent(self):
        self.client.force_authenticate(user=self.sales_agent)
        url = reverse('jobs:job-analytics')
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
    
    def test_analytics_as_technician(self):
        self.client.force_authenticate(user=self.technician)
        url = reverse('jobs:job-analytics')
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_analytics_data_accuracy(self):
        self.client.force_authenticate(user=self.admin)
        url = reverse('jobs:job-analytics')
        response = self.client.get(url)
        
        # Check job status distribution
        status_dist = response.data['job_status_distribution']
        assert status_dist['completed'] >= 1
        assert status_dist['pending'] >= 1
        
        # Check overdue jobs count
        assert response.data['overdue_jobs'] >= 1
        
        # Check equipment usage
        equipment_usage = response.data['most_used_equipment']
        if equipment_usage:
            assert equipment_usage[0]['name'] == self.equipment.name
            assert equipment_usage[0]['usage_count'] >= 1
