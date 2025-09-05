from django.db import models


class Equipment(models.Model):
    """Global equipment catalog model"""
    
    class EquipmentType(models.TextChoices):
        TOOL = 'tool', 'Tool'
        VEHICLE = 'vehicle', 'Vehicle'
        INSTRUMENT = 'instrument', 'Instrument'
        SAFETY = 'safety', 'Safety Equipment'
        OTHER = 'other', 'Other'
    
    name = models.CharField(max_length=200)
    type = models.CharField(
        max_length=20,
        choices=EquipmentType.choices,
        default=EquipmentType.TOOL
    )
    serial_number = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} ({self.serial_number})"