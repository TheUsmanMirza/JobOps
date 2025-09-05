import pytest
from django.utils import timezone
from datetime import timedelta
from unittest.mock import patch

from jobs.models import Job
from jobs.tasks import check_overdue_jobs, reset_overdue_jobs
from .factories import JobFactory, OverdueJobFactory, CompletedJobFactory


@pytest.mark.django_db
class TestCeleryTasks:
    """Test Celery background tasks"""
    
    def setup_method(self):
        # Clear any existing jobs to ensure test isolation
        Job.objects.all().delete()
        
        # Create test jobs with different statuses and dates
        self.current_job = JobFactory(
            scheduled_date=timezone.now() + timedelta(hours=1),
            overdue=False
        )
        
        self.overdue_pending_job = JobFactory(
            scheduled_date=timezone.now() - timedelta(hours=1),
            status=Job.Status.PENDING,
            overdue=False
        )
        
        self.overdue_in_progress_job = JobFactory(
            scheduled_date=timezone.now() - timedelta(days=1),
            status=Job.Status.IN_PROGRESS,
            overdue=False
        )
        
        self.completed_overdue_job = CompletedJobFactory(
            scheduled_date=timezone.now() - timedelta(days=2),
            overdue=True
        )
        
        self.already_overdue_job = OverdueJobFactory()
    
    def test_check_overdue_jobs_marks_overdue(self):
        """Test that check_overdue_jobs marks appropriate jobs as overdue"""
        
        # Run the task
        result = check_overdue_jobs()
        
        # Refresh objects from database
        self.current_job.refresh_from_db()
        self.overdue_pending_job.refresh_from_db()
        self.overdue_in_progress_job.refresh_from_db()
        self.completed_overdue_job.refresh_from_db()
        self.already_overdue_job.refresh_from_db()
        
        # Current job should not be overdue
        assert not self.current_job.overdue
        
        # Overdue pending and in-progress jobs should be marked as overdue
        assert self.overdue_pending_job.overdue
        assert self.overdue_in_progress_job.overdue
        
        # Completed job should remain unchanged
        assert self.completed_overdue_job.overdue
        
        # Already overdue job should remain overdue
        assert self.already_overdue_job.overdue
        
        # Check return message
        assert "Marked 2 jobs as overdue" in result
    
    def test_check_overdue_jobs_no_overdue(self):
        """Test check_overdue_jobs when no jobs need to be marked overdue"""
        
        # Mark all overdue jobs as already overdue
        Job.objects.filter(
            scheduled_date__lt=timezone.now(),
            status__in=[Job.Status.PENDING, Job.Status.IN_PROGRESS]
        ).update(overdue=True)
        
        result = check_overdue_jobs()
        assert "Marked 0 jobs as overdue" in result
    
    def test_reset_overdue_jobs(self):
        """Test that reset_overdue_jobs resets completed/cancelled jobs"""
        
        # Clear existing jobs to ensure clean test
        Job.objects.all().delete()
        
        # Create completed and cancelled jobs that are marked overdue
        completed_job = CompletedJobFactory(overdue=True)
        cancelled_job = JobFactory(
            status=Job.Status.CANCELLED,
            overdue=True
        )
        
        # Run the reset task
        result = reset_overdue_jobs()
        
        # Refresh objects
        completed_job.refresh_from_db()
        cancelled_job.refresh_from_db()
        
        # Both should no longer be overdue
        assert not completed_job.overdue
        assert not cancelled_job.overdue
        
        # Check return message
        assert "Reset overdue flag for 2 jobs" in result
    
    def test_reset_overdue_jobs_no_reset_needed(self):
        """Test reset_overdue_jobs when no jobs need reset"""
        
        # Clear existing jobs to ensure clean test
        Job.objects.all().delete()
        
        result = reset_overdue_jobs()
        assert "Reset overdue flag for 0 jobs" in result
    
    @patch('jobs.tasks.timezone.now')
    def test_check_overdue_jobs_with_mocked_time(self, mock_now):
        """Test overdue detection with mocked time"""
        
        # Clear existing jobs to ensure clean test
        Job.objects.all().delete()
        
        # Set mock time to a fixed datetime
        from datetime import datetime
        mock_time = timezone.make_aware(datetime(2024, 1, 15, 12, 0, 0))
        mock_now.return_value = mock_time
        
        # Create job scheduled for "yesterday" (relative to mock time)
        past_job = JobFactory(
            scheduled_date=mock_time - timedelta(days=1),
            status=Job.Status.PENDING,
            overdue=False
        )
        
        # Create job scheduled for "tomorrow" (relative to mock time)
        future_job = JobFactory(
            scheduled_date=mock_time + timedelta(days=1),
            status=Job.Status.PENDING,
            overdue=False
        )
        
        # Run the task
        check_overdue_jobs()
        
        # Refresh objects
        past_job.refresh_from_db()
        future_job.refresh_from_db()
        
        # Only past job should be overdue
        assert past_job.overdue
        assert not future_job.overdue
    
    def test_overdue_detection_ignores_completed_jobs(self):
        """Test that completed jobs are not marked as overdue"""
        
        completed_job = CompletedJobFactory(
            scheduled_date=timezone.now() - timedelta(days=1),
            overdue=False
        )
        
        check_overdue_jobs()
        
        completed_job.refresh_from_db()
        assert not completed_job.overdue
    
    def test_overdue_detection_ignores_cancelled_jobs(self):
        """Test that cancelled jobs are not marked as overdue"""
        
        cancelled_job = JobFactory(
            scheduled_date=timezone.now() - timedelta(days=1),
            status=Job.Status.CANCELLED,
            overdue=False
        )
        
        check_overdue_jobs()
        
        cancelled_job.refresh_from_db()
        assert not cancelled_job.overdue
    
    def test_multiple_runs_dont_duplicate_overdue(self):
        """Test that running check_overdue_jobs multiple times doesn't cause issues"""
        
        # Clear existing jobs to ensure clean test
        Job.objects.all().delete()
        
        overdue_job = JobFactory(
            scheduled_date=timezone.now() - timedelta(hours=1),
            status=Job.Status.PENDING,
            overdue=False
        )
        
        # Run the task twice
        result1 = check_overdue_jobs()
        result2 = check_overdue_jobs()
        
        # First run should mark 1 job as overdue
        assert "Marked 1 jobs as overdue" in result1
        
        # Second run should mark 0 jobs as overdue (already marked)
        assert "Marked 0 jobs as overdue" in result2
        
        # Job should be overdue
        overdue_job.refresh_from_db()
        assert overdue_job.overdue
