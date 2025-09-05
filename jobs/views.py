from rest_framework import generics, permissions, status, serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from django.utils import timezone
from django.db.models import Q
from datetime import datetime, timedelta
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes
from .models import Job, JobTask
from .serializers import (
    JobSerializer, JobListSerializer, JobTaskSerializer, 
    JobTaskCreateSerializer, TechnicianDashboardSerializer
)
from accounts.permissions import IsAdminOrSalesAgent, CanUpdateJobProgress


class JobListCreateView(generics.ListCreateAPIView):
    """List all jobs or create a new job"""
    queryset = Job.objects.all().select_related('created_by', 'assigned_to')
    
    def get_serializer_class(self):
        if self.request.method == 'GET':
            return JobListSerializer
        return JobSerializer
    
    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAdminOrSalesAgent()]
        return [permissions.IsAuthenticated()]
    
    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class JobDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update or delete a job"""
    queryset = Job.objects.all().select_related('created_by', 'assigned_to')
    serializer_class = JobSerializer
    
    def get_permissions(self):
        if self.request.method in ['PUT', 'PATCH', 'DELETE']:
            return [IsAdminOrSalesAgent()]
        return [permissions.IsAuthenticated()]


class JobTaskListCreateView(generics.ListCreateAPIView):
    """List tasks for a job or create a new task"""
    serializer_class = JobTaskSerializer
    
    def get_queryset(self):
        job_id = self.kwargs['job_id']
        return JobTask.objects.filter(job_id=job_id).prefetch_related('required_equipment')
    
    def get_serializer_class(self):
        if self.request.method == 'POST':
            return JobTaskCreateSerializer
        return JobTaskSerializer
    
    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAdminOrSalesAgent()]
        return [permissions.IsAuthenticated()]
    
    def perform_create(self, serializer):
        job_id = self.kwargs['job_id']
        try:
            job = Job.objects.get(id=job_id)
            serializer.save(job=job)
        except Job.DoesNotExist:
            raise serializers.ValidationError("Job not found")


class JobTaskDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update or delete a job task"""
    queryset = JobTask.objects.all().prefetch_related('required_equipment')
    serializer_class = JobTaskSerializer
    permission_classes = [CanUpdateJobProgress]


@extend_schema(
    summary="Technician Dashboard",
    description="Get upcoming and in-progress tasks for the authenticated technician, grouped by date",
    responses={
        200: {
            'type': 'object',
            'description': 'Tasks grouped by date (ISO format as keys)'
        },
        403: {'description': 'Only technicians can access this endpoint'}
    }
)
@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def technician_dashboard(request):
    """Technician dashboard showing upcoming and in-progress tasks"""
    user = request.user
    
    # Only technicians can access their dashboard
    if not user.is_technician:
        return Response(
            {'error': 'Only technicians can access this endpoint'}, 
            status=status.HTTP_403_FORBIDDEN
        )
    
    # Get tasks assigned to this technician
    today = timezone.now().date()
    upcoming_date = today + timedelta(days=7)  # Show next 7 days
    
    tasks = JobTask.objects.filter(
        job__assigned_to=user,
        status__in=['pending', 'in_progress'],
        job__scheduled_date__date__lte=upcoming_date
    ).select_related('job').prefetch_related('required_equipment').order_by('job__scheduled_date')
    
    # Group tasks by date
    grouped_tasks = {}
    for task in tasks:
        date_key = task.job.scheduled_date.date()
        if date_key not in grouped_tasks:
            grouped_tasks[date_key] = []
        grouped_tasks[date_key].append(task)
    
    # Serialize grouped data
    result = {}
    for date, task_list in grouped_tasks.items():
        serializer = TechnicianDashboardSerializer(task_list, many=True)
        result[date.isoformat()] = serializer.data
    
    return Response(result)


@api_view(['PATCH'])
@permission_classes([permissions.IsAuthenticated])
def update_task_status(request, task_id):
    """Update task status (only assigned technician can update)"""
    try:
        task = JobTask.objects.get(id=task_id)
    except JobTask.DoesNotExist:
        return Response({'error': 'Task not found'}, status=status.HTTP_404_NOT_FOUND)
    
    # Check if user is assigned technician
    if task.job.assigned_to != request.user:
        return Response(
            {'error': 'Only assigned technician can update task status'}, 
            status=status.HTTP_403_FORBIDDEN
        )
    
    new_status = request.data.get('status')
    if new_status not in [choice[0] for choice in JobTask.Status.choices]:
        return Response(
            {'error': 'Invalid status'}, 
            status=status.HTTP_400_BAD_REQUEST
        )
    
    task.status = new_status
    task.save()
    
    serializer = JobTaskSerializer(task)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsAdminOrSalesAgent])
def job_analytics(request):
    """Admin-only endpoint for job analytics"""
    # Average task completion time
    completed_tasks = JobTask.objects.filter(
        status='completed',
        completed_at__isnull=False
    )
    
    total_tasks = completed_tasks.count()
    if total_tasks > 0:
        # Calculate average time from creation to completion
        total_time = sum([
            (task.completed_at - task.created_at).total_seconds() 
            for task in completed_tasks
        ])
        avg_completion_time = total_time / total_tasks / 3600  # in hours
    else:
        avg_completion_time = 0
    
    # Most used equipment
    from equipment.models import Equipment
    from django.db.models import Count
    
    equipment_usage = Equipment.objects.annotate(
        usage_count=Count('required_for_tasks')
    ).filter(usage_count__gt=0).order_by('-usage_count')[:5]
    
    equipment_data = [
        {'name': eq.name, 'usage_count': eq.usage_count}
        for eq in equipment_usage
    ]
    
    # Job status distribution
    job_stats = {}
    for status_choice in Job.Status.choices:
        status_key = status_choice[0]
        count = Job.objects.filter(status=status_key).count()
        job_stats[status_key] = count
    
    return Response({
        'average_task_completion_time_hours': round(avg_completion_time, 2),
        'most_used_equipment': equipment_data,
        'job_status_distribution': job_stats,
        'total_jobs': Job.objects.count(),
        'total_tasks': JobTask.objects.count(),
        'overdue_jobs': Job.objects.filter(overdue=True).count()
    })