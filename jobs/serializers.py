from rest_framework import serializers
from django.utils import timezone
from drf_spectacular.utils import extend_schema_field
from .models import Job, JobTask
from accounts.serializers import UserSerializer
from equipment.serializers import EquipmentListSerializer


class JobTaskSerializer(serializers.ModelSerializer):
    """Serializer for JobTask model"""
    required_equipment = EquipmentListSerializer(many=True, read_only=True)
    required_equipment_ids = serializers.ListField(
        child=serializers.IntegerField(), write_only=True, required=False
    )
    
    class Meta:
        model = JobTask
        fields = [
            'id', 'title', 'description', 'status', 'order', 
            'required_equipment', 'required_equipment_ids', 
            'completed_at', 'created_at', 'updated_at'
        ]
        read_only_fields = ('id', 'completed_at', 'created_at', 'updated_at')
    
    def create(self, validated_data):
        equipment_ids = validated_data.pop('required_equipment_ids', [])
        task = JobTask.objects.create(**validated_data)
        if equipment_ids:
            from equipment.models import Equipment
            equipment_objects = Equipment.objects.filter(id__in=equipment_ids, is_active=True)
            task.required_equipment.set(equipment_objects)
        return task
    
    def update(self, instance, validated_data):
        equipment_ids = validated_data.pop('required_equipment_ids', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        
        if equipment_ids is not None:
            from equipment.models import Equipment
            equipment_objects = Equipment.objects.filter(id__in=equipment_ids, is_active=True)
            instance.required_equipment.set(equipment_objects)
        
        return instance


class JobTaskCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating JobTask"""
    required_equipment_ids = serializers.ListField(
        child=serializers.IntegerField(), write_only=True, required=False
    )
    
    class Meta:
        model = JobTask
        fields = ['id', 'title', 'description', 'order', 'required_equipment_ids']
        read_only_fields = ['id']
    
    def create(self, validated_data):
        equipment_ids = validated_data.pop('required_equipment_ids', [])
        task = JobTask.objects.create(**validated_data)
        if equipment_ids:
            from equipment.models import Equipment
            equipment_objects = Equipment.objects.filter(id__in=equipment_ids, is_active=True)
            task.required_equipment.set(equipment_objects)
        return task


class JobSerializer(serializers.ModelSerializer):
    """Serializer for Job model"""
    tasks = JobTaskSerializer(many=True, read_only=True)
    created_by = UserSerializer(read_only=True)
    assigned_to = UserSerializer(read_only=True)
    assigned_to_id = serializers.IntegerField(
        write_only=True, allow_null=True, required=False
    )
    can_be_completed = serializers.BooleanField(read_only=True)
    
    class Meta:
        model = Job
        fields = [
            'id', 'title', 'description', 'client_name', 'status', 'priority',
            'created_by', 'assigned_to', 'assigned_to_id', 'scheduled_date',
            'overdue', 'tasks', 'can_be_completed', 'created_at', 'updated_at'
        ]
        read_only_fields = ('id', 'overdue', 'created_at', 'updated_at')
    
    def validate_assigned_to_id(self, value):
        if value is not None:
            from accounts.models import User
            try:
                user = User.objects.get(id=value, role=User.Role.TECHNICIAN, is_active=True)
                return user
            except User.DoesNotExist:
                raise serializers.ValidationError("Invalid technician ID")
        return None
    
    def create(self, validated_data):
        assigned_to_id = validated_data.pop('assigned_to_id', None)
        job = Job.objects.create(**validated_data)
        if assigned_to_id:
            job.assigned_to = assigned_to_id
            job.save()
        return job
    
    def update(self, instance, validated_data):
        assigned_to_id = validated_data.pop('assigned_to_id', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        
        if assigned_to_id is not None:
            instance.assigned_to = assigned_to_id
        
        instance.save()
        return instance
    
    def validate_status(self, value):
        """Validate status changes"""
        if self.instance and value == Job.Status.COMPLETED:
            if not self.instance.can_be_completed:
                raise serializers.ValidationError(
                    "Cannot mark job as completed. Some tasks are still pending."
                )
        return value


class JobListSerializer(serializers.ModelSerializer):
    """Simplified serializer for job lists"""
    created_by = serializers.StringRelatedField()
    assigned_to = serializers.StringRelatedField()
    task_count = serializers.SerializerMethodField()
    completed_tasks = serializers.SerializerMethodField()
    
    class Meta:
        model = Job
        fields = [
            'id', 'title', 'client_name', 'status', 'priority',
            'created_by', 'assigned_to', 'scheduled_date', 'overdue',
            'task_count', 'completed_tasks', 'created_at'
        ]
    
    @extend_schema_field(serializers.IntegerField())
    def get_task_count(self, obj):
        return obj.tasks.count()
    
    @extend_schema_field(serializers.IntegerField())
    def get_completed_tasks(self, obj):
        return obj.tasks.filter(status='completed').count()


class TechnicianDashboardSerializer(serializers.ModelSerializer):
    """Serializer for technician dashboard view"""
    job_title = serializers.CharField(source='job.title')
    job_client = serializers.CharField(source='job.client_name')
    job_priority = serializers.CharField(source='job.priority')
    job_scheduled_date = serializers.DateTimeField(source='job.scheduled_date')
    required_equipment = EquipmentListSerializer(many=True, read_only=True)
    
    class Meta:
        model = JobTask
        fields = [
            'id', 'title', 'description', 'status', 'order',
            'job_title', 'job_client', 'job_priority', 'job_scheduled_date',
            'required_equipment', 'created_at'
        ]
