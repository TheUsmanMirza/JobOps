from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom User model with role-based access"""
    
    class Role(models.TextChoices):
        ADMIN = 'admin', 'Admin'
        TECHNICIAN = 'technician', 'Technician'
        SALES_AGENT = 'sales_agent', 'Sales Agent'
    
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.TECHNICIAN
    )
    phone = models.CharField(max_length=15, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"
    
    @property
    def is_admin(self):
        return self.role == self.Role.ADMIN
    
    @property
    def is_technician(self):
        return self.role == self.Role.TECHNICIAN
    
    @property
    def is_sales_agent(self):
        return self.role == self.Role.SALES_AGENT