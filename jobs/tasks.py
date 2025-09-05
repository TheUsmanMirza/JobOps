from celery import shared_task
from django.utils import timezone
from .models import Job


@shared_task
def check_overdue_jobs():
    """Check and update overdue jobs"""
    now = timezone.now()
    
    # Find jobs that are past their scheduled date and not completed
    overdue_jobs = Job.objects.filter(
        scheduled_date__lt=now,
        status__in=[Job.Status.PENDING, Job.Status.IN_PROGRESS],
        overdue=False
    )
    
    # Mark them as overdue
    updated_count = overdue_jobs.update(overdue=True)
    
    print(f"Marked {updated_count} jobs as overdue")
    return f"Marked {updated_count} jobs as overdue"


@shared_task
def reset_overdue_jobs():
    """Reset overdue flag for completed or cancelled jobs"""
    reset_jobs = Job.objects.filter(
        status__in=[Job.Status.COMPLETED, Job.Status.CANCELLED],
        overdue=True
    )
    
    updated_count = reset_jobs.update(overdue=False)
    
    print(f"Reset overdue flag for {updated_count} jobs")
    return f"Reset overdue flag for {updated_count} jobs"
