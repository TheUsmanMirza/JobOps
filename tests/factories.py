import factory
from factory.django import DjangoModelFactory
from django.utils import timezone
from datetime import timedelta

from accounts.models import User
from equipment.models import Equipment
from jobs.models import Job, JobTask


class UserFactory(DjangoModelFactory):
    """Factory for User model"""
    
    class Meta:
        model = User
        skip_postgeneration_save = True
    
    username = factory.Sequence(lambda n: f"user{n}")
    email = factory.LazyAttribute(lambda obj: f"{obj.username}@example.com")
    first_name = factory.Faker('first_name')
    last_name = factory.Faker('last_name')
    role = User.Role.TECHNICIAN
    is_active = True
    
    @factory.post_generation
    def password(obj, create, extracted, **kwargs):
        if not create:
            return
        password = extracted or 'testpass123'
        obj.set_password(password)
        obj.save()


class AdminUserFactory(UserFactory):
    """Factory for Admin User"""
    role = User.Role.ADMIN
    is_staff = True
    is_superuser = True


class SalesAgentFactory(UserFactory):
    """Factory for Sales Agent User"""
    role = User.Role.SALES_AGENT


class TechnicianFactory(UserFactory):
    """Factory for Technician User"""
    role = User.Role.TECHNICIAN


class EquipmentFactory(DjangoModelFactory):
    """Factory for Equipment model"""
    
    class Meta:
        model = Equipment
    
    name = factory.Faker('word')
    type = Equipment.EquipmentType.TOOL
    serial_number = factory.Sequence(lambda n: f"SN{n:06d}")
    description = factory.Faker('text', max_nb_chars=200)
    is_active = True


class JobFactory(DjangoModelFactory):
    """Factory for Job model"""
    
    class Meta:
        model = Job
    
    title = factory.Faker('sentence', nb_words=4)
    description = factory.Faker('text', max_nb_chars=500)
    client_name = factory.Faker('company')
    status = Job.Status.PENDING
    priority = Job.Priority.MEDIUM
    created_by = factory.SubFactory(SalesAgentFactory)
    assigned_to = factory.SubFactory(TechnicianFactory)
    scheduled_date = factory.LazyFunction(lambda: timezone.now() + timedelta(days=1))
    overdue = False


class JobTaskFactory(DjangoModelFactory):
    """Factory for JobTask model"""
    
    class Meta:
        model = JobTask
        skip_postgeneration_save = True
    
    job = factory.SubFactory(JobFactory)
    title = factory.Faker('sentence', nb_words=3)
    description = factory.Faker('text', max_nb_chars=300)
    status = JobTask.Status.PENDING
    order = factory.Sequence(lambda n: n + 1)
    
    @factory.post_generation
    def required_equipment(self, create, extracted, **kwargs):
        if not create:
            return
        
        if extracted:
            for equipment in extracted:
                self.required_equipment.add(equipment)


# Specialized factories for different scenarios

class OverdueJobFactory(JobFactory):
    """Factory for overdue jobs"""
    scheduled_date = factory.LazyFunction(lambda: timezone.now() - timedelta(days=1))
    overdue = True
    status = Job.Status.IN_PROGRESS


class CompletedJobFactory(JobFactory):
    """Factory for completed jobs"""
    status = Job.Status.COMPLETED


class CompletedJobTaskFactory(JobTaskFactory):
    """Factory for completed job tasks"""
    status = JobTask.Status.COMPLETED
    completed_at = factory.LazyFunction(timezone.now)


class InProgressJobTaskFactory(JobTaskFactory):
    """Factory for in-progress job tasks"""
    status = JobTask.Status.IN_PROGRESS


class UrgentJobFactory(JobFactory):
    """Factory for urgent priority jobs"""
    priority = Job.Priority.URGENT
    scheduled_date = factory.LazyFunction(lambda: timezone.now() + timedelta(hours=4))
