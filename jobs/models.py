from django.db import models
from django.conf import settings
from equipment.models import Equipment


class Job(models.Model):
    """Main job model representing a work order"""
    
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        IN_PROGRESS = 'in_progress', 'In Progress'
        COMPLETED = 'completed', 'Completed'
        CANCELLED = 'cancelled', 'Cancelled'
    
    class Priority(models.TextChoices):
        LOW = 'low', 'Low'
        MEDIUM = 'medium', 'Medium'
        HIGH = 'high', 'High'
        URGENT = 'urgent', 'Urgent'
    
    title = models.CharField(max_length=200)
    description = models.TextField()
    client_name = models.CharField(max_length=200)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )
    priority = models.CharField(
        max_length=20,
        choices=Priority.choices,
        default=Priority.MEDIUM
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_jobs'
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assigned_jobs',
        limit_choices_to={'role': 'technician'}
    )
    scheduled_date = models.DateTimeField()
    overdue = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.title} - {self.client_name}"
    
    @property
    def can_be_completed(self):
        """Check if all job tasks are completed"""
        return not self.tasks.filter(status__in=['pending', 'in_progress']).exists()
    
    def update_status_based_on_tasks(self):
        """Update job status based on task completion"""
        tasks = self.tasks.all()
        if not tasks.exists():
            return
        
        if tasks.filter(status='in_progress').exists():
            self.status = self.Status.IN_PROGRESS
        elif all(task.status == 'completed' for task in tasks):
            self.status = self.Status.COMPLETED
        elif not tasks.filter(status__in=['in_progress', 'completed']).exists():
            self.status = self.Status.PENDING
        
        self.save()


class JobTask(models.Model):
    """Individual tasks within a job"""
    
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        IN_PROGRESS = 'in_progress', 'In Progress'
        COMPLETED = 'completed', 'Completed'
        CANCELLED = 'cancelled', 'Cancelled'
    
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='tasks')
    title = models.CharField(max_length=200)
    description = models.TextField()
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )
    order = models.PositiveIntegerField(default=0)
    required_equipment = models.ManyToManyField(
        Equipment,
        blank=True,
        related_name='required_for_tasks'
    )
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['job', 'order']
        unique_together = ['job', 'order']
    
    def __str__(self):
        return f"{self.job.title} - {self.title}"
    
    def save(self, *args, **kwargs):
        # Set completed_at when status changes to completed
        if self.status == self.Status.COMPLETED and not self.completed_at:
            from django.utils import timezone
            self.completed_at = timezone.now()
        elif self.status != self.Status.COMPLETED:
            self.completed_at = None
            
        super().save(*args, **kwargs)
        
        # Update parent job status
        self.job.update_status_based_on_tasks()