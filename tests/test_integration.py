import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from jobs.models import Job, JobTask
from .factories import (
    AdminUserFactory, SalesAgentFactory, TechnicianFactory,
    JobFactory, JobTaskFactory, EquipmentFactory
)


@pytest.mark.django_db
@pytest.mark.integration
class TestJobWorkflow:
    """Integration tests for complete job workflows"""
    
    def setup_method(self):
        self.client = APIClient()
        self.admin = AdminUserFactory()
        self.sales_agent = SalesAgentFactory()
        self.technician = TechnicianFactory()
        self.equipment = EquipmentFactory()
    
    def test_complete_job_lifecycle(self):
        """Test a complete job lifecycle from creation to completion"""
        
        # 1. Sales agent creates a job
        self.client.force_authenticate(user=self.sales_agent)
        job_url = reverse('jobs:job-list-create')
        job_data = {
            'title': 'Complete Workflow Job',
            'description': 'Testing complete workflow',
            'client_name': 'Test Client',
            'priority': Job.Priority.HIGH,
            'assigned_to_id': self.technician.id,
            'scheduled_date': '2024-12-01T10:00:00Z'
        }
        
        job_response = self.client.post(job_url, job_data)
        assert job_response.status_code == status.HTTP_201_CREATED
        job_id = job_response.data['id']
        
        # 2. Sales agent adds tasks to the job
        task_url = reverse('jobs:job-task-list-create', kwargs={'job_id': job_id})
        
        task1_data = {
            'title': 'First Task',
            'description': 'Initial inspection',
            'order': 1,
            'required_equipment_ids': [self.equipment.id]
        }
        task1_response = self.client.post(task_url, task1_data)
        assert task1_response.status_code == status.HTTP_201_CREATED
        task1_id = task1_response.data['id']
        
        task2_data = {
            'title': 'Second Task',
            'description': 'Main work',
            'order': 2
        }
        task2_response = self.client.post(task_url, task2_data)
        assert task2_response.status_code == status.HTTP_201_CREATED
        task2_id = task2_response.data['id']
        
        # 3. Technician views their dashboard
        self.client.force_authenticate(user=self.technician)
        dashboard_url = reverse('jobs:technician-dashboard')
        dashboard_response = self.client.get(dashboard_url)
        assert dashboard_response.status_code == status.HTTP_200_OK
        
        # Should see the tasks in dashboard
        all_tasks = []
        for date_tasks in dashboard_response.data.values():
            all_tasks.extend(date_tasks)
        
        task_titles = [task['title'] for task in all_tasks]
        assert 'First Task' in task_titles
        assert 'Second Task' in task_titles
        
        # 4. Technician starts working on first task
        task_status_url = reverse('jobs:update-task-status', kwargs={'task_id': task1_id})
        status_data = {'status': JobTask.Status.IN_PROGRESS}
        status_response = self.client.patch(task_status_url, status_data)
        assert status_response.status_code == status.HTTP_200_OK
        
        # 5. Check that job status updated automatically
        job_detail_url = reverse('jobs:job-detail', kwargs={'pk': job_id})
        job_detail_response = self.client.get(job_detail_url)
        assert job_detail_response.data['status'] == Job.Status.IN_PROGRESS
        
        # 6. Technician completes first task
        status_data = {'status': JobTask.Status.COMPLETED}
        status_response = self.client.patch(task_status_url, status_data)
        assert status_response.status_code == status.HTTP_200_OK
        
        # 7. Technician completes second task
        task2_status_url = reverse('jobs:update-task-status', kwargs={'task_id': task2_id})
        status_response = self.client.patch(task2_status_url, status_data)
        assert status_response.status_code == status.HTTP_200_OK
        
        # 8. Sales agent marks job as completed
        self.client.force_authenticate(user=self.sales_agent)
        job_update_data = {'status': Job.Status.COMPLETED}
        job_update_response = self.client.patch(job_detail_url, job_update_data)
        assert job_update_response.status_code == status.HTTP_200_OK
        
        # 9. Verify final state
        final_job_response = self.client.get(job_detail_url)
        assert final_job_response.data['status'] == Job.Status.COMPLETED
        assert final_job_response.data['can_be_completed'] == True
        
        # Check that all tasks are completed
        for task in final_job_response.data['tasks']:
            assert task['status'] == JobTask.Status.COMPLETED
            if task['id'] == task1_id:
                assert task['completed_at'] is not None
    
    def test_job_creation_with_invalid_technician(self):
        """Test job creation with invalid technician ID"""
        
        self.client.force_authenticate(user=self.sales_agent)
        url = reverse('jobs:job-list-create')
        data = {
            'title': 'Invalid Tech Job',
            'description': 'Job with invalid technician',
            'client_name': 'Test Client',
            'assigned_to_id': 99999,  # Non-existent ID
            'scheduled_date': '2024-12-01T10:00:00Z'
        }
        
        response = self.client.post(url, data)
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_task_equipment_assignment(self):
        """Test task creation with equipment assignment"""
        
        job = JobFactory(created_by=self.sales_agent)
        equipment1 = EquipmentFactory(name="Equipment 1")
        equipment2 = EquipmentFactory(name="Equipment 2")
        
        self.client.force_authenticate(user=self.sales_agent)
        url = reverse('jobs:job-task-list-create', kwargs={'job_id': job.id})
        data = {
            'title': 'Equipment Task',
            'description': 'Task with equipment',
            'order': 1,
            'required_equipment_ids': [equipment1.id, equipment2.id]
        }
        
        response = self.client.post(url, data)
        assert response.status_code == status.HTTP_201_CREATED
        
        # Verify equipment was assigned
        task = JobTask.objects.get(id=response.data['id'])
        assigned_equipment = list(task.required_equipment.all())
        assert len(assigned_equipment) == 2
        assert equipment1 in assigned_equipment
        assert equipment2 in assigned_equipment
    
    def test_unauthorized_task_update(self):
        """Test that technicians can only update their assigned tasks"""
        
        other_technician = TechnicianFactory()
        job = JobFactory(assigned_to=other_technician)
        task = JobTaskFactory(job=job)
        
        # Try to update task as wrong technician
        self.client.force_authenticate(user=self.technician)
        url = reverse('jobs:update-task-status', kwargs={'task_id': task.id})
        data = {'status': JobTask.Status.COMPLETED}
        
        response = self.client.patch(url, data)
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_job_completion_validation(self):
        """Test that jobs cannot be completed with pending tasks"""
        
        job = JobFactory(created_by=self.sales_agent)
        JobTaskFactory(job=job, status=JobTask.Status.PENDING)
        JobTaskFactory(job=job, status=JobTask.Status.COMPLETED)
        
        self.client.force_authenticate(user=self.sales_agent)
        url = reverse('jobs:job-detail', kwargs={'pk': job.id})
        data = {'status': Job.Status.COMPLETED}
        
        response = self.client.patch(url, data)
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert 'Cannot mark job as completed' in str(response.data)


@pytest.mark.django_db
@pytest.mark.integration
class TestPermissionIntegration:
    """Integration tests for permission system"""
    
    def setup_method(self):
        self.client = APIClient()
        self.admin = AdminUserFactory()
        self.sales_agent = SalesAgentFactory()
        self.technician = TechnicianFactory()
    
    def test_admin_full_access(self):
        """Test that admin has full access to all endpoints"""
        
        self.client.force_authenticate(user=self.admin)
        
        # Can access user management
        users_url = reverse('accounts:user-list-create')
        response = self.client.get(users_url)
        assert response.status_code == status.HTTP_200_OK
        
        # Can create jobs
        jobs_url = reverse('jobs:job-list-create')
        job_data = {
            'title': 'Admin Job',
            'description': 'Job by admin',
            'client_name': 'Admin Client',
            'scheduled_date': '2024-12-01T10:00:00Z'
        }
        response = self.client.post(jobs_url, job_data)
        assert response.status_code == status.HTTP_201_CREATED
        
        # Can access analytics
        analytics_url = reverse('jobs:job-analytics')
        response = self.client.get(analytics_url)
        assert response.status_code == status.HTTP_200_OK
    
    def test_sales_agent_permissions(self):
        """Test sales agent permissions"""
        
        self.client.force_authenticate(user=self.sales_agent)
        
        # Cannot access user management
        users_url = reverse('accounts:user-list-create')
        response = self.client.get(users_url)
        assert response.status_code == status.HTTP_403_FORBIDDEN
        
        # Can create jobs
        jobs_url = reverse('jobs:job-list-create')
        job_data = {
            'title': 'Sales Job',
            'description': 'Job by sales agent',
            'client_name': 'Sales Client',
            'scheduled_date': '2024-12-01T10:00:00Z'
        }
        response = self.client.post(jobs_url, job_data)
        assert response.status_code == status.HTTP_201_CREATED
        
        # Can access analytics
        analytics_url = reverse('jobs:job-analytics')
        response = self.client.get(analytics_url)
        assert response.status_code == status.HTTP_200_OK
    
    def test_technician_permissions(self):
        """Test technician permissions"""
        
        self.client.force_authenticate(user=self.technician)
        
        # Cannot access user management
        users_url = reverse('accounts:user-list-create')
        response = self.client.get(users_url)
        assert response.status_code == status.HTTP_403_FORBIDDEN
        
        # Cannot create jobs
        jobs_url = reverse('jobs:job-list-create')
        job_data = {
            'title': 'Tech Job',
            'description': 'Job by technician',
            'client_name': 'Tech Client',
            'scheduled_date': '2024-12-01T10:00:00Z'
        }
        response = self.client.post(jobs_url, job_data)
        assert response.status_code == status.HTTP_403_FORBIDDEN
        
        # Cannot access analytics
        analytics_url = reverse('jobs:job-analytics')
        response = self.client.get(analytics_url)
        assert response.status_code == status.HTTP_403_FORBIDDEN
        
        # Can access technician dashboard
        dashboard_url = reverse('jobs:technician-dashboard')
        response = self.client.get(dashboard_url)
        assert response.status_code == status.HTTP_200_OK
