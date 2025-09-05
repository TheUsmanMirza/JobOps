from rest_framework import serializers
from .models import Equipment


class EquipmentSerializer(serializers.ModelSerializer):
    """Serializer for Equipment model"""
    
    class Meta:
        model = Equipment
        fields = [
            'id', 'name', 'type', 'serial_number', 'description', 
            'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ('id', 'created_at', 'updated_at')


class EquipmentListSerializer(serializers.ModelSerializer):
    """Simplified serializer for equipment lists"""
    
    class Meta:
        model = Equipment
        fields = ['id', 'name', 'type', 'serial_number', 'is_active']
