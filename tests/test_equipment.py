import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from equipment.models import Equipment
from .factories import AdminUserFactory, TechnicianFactory, EquipmentFactory


@pytest.mark.django_db
class TestEquipmentModel:
    """Test Equipment model functionality"""
    
    def test_equipment_creation(self):
        equipment = EquipmentFactory()
        assert equipment.name
        assert equipment.serial_number
        assert equipment.type == Equipment.EquipmentType.TOOL
        assert equipment.is_active
    
    def test_equipment_str_representation(self):
        equipment = EquipmentFactory(name="Test Drill", serial_number="TD001")
        expected = "Test Drill (TD001)"
        assert str(equipment) == expected
    
    def test_equipment_ordering(self):
        equipment2 = EquipmentFactory(name="Zebra Tool")
        equipment1 = EquipmentFactory(name="Alpha Tool")
        
        equipment_list = list(Equipment.objects.all())
        assert equipment_list[0] == equipment1  # Alpha comes first
        assert equipment_list[1] == equipment2


@pytest.mark.django_db
class TestEquipmentAPI:
    """Test equipment management endpoints"""
    
    def setup_method(self):
        self.client = APIClient()
        self.admin = AdminUserFactory()
        self.technician = TechnicianFactory()
        self.equipment1 = EquipmentFactory(name="Drill Set", is_active=True)
        self.equipment2 = EquipmentFactory(name="Inactive Tool", is_active=False)
    
    def test_list_equipment_authenticated(self):
        self.client.force_authenticate(user=self.technician)
        url = reverse('equipment:equipment-list-create')
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        # Should only return active equipment
        assert len(response.data['results']) == 1
        assert response.data['results'][0]['name'] == "Drill Set"
    
    def test_list_equipment_unauthenticated(self):
        url = reverse('equipment:equipment-list-create')
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_create_equipment_as_admin(self):
        self.client.force_authenticate(user=self.admin)
        url = reverse('equipment:equipment-list-create')
        data = {
            'name': 'New Equipment',
            'type': Equipment.EquipmentType.INSTRUMENT,
            'serial_number': 'NE001',
            'description': 'A new piece of equipment'
        }
        response = self.client.post(url, data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert Equipment.objects.filter(name='New Equipment').exists()
    
    def test_create_equipment_as_technician(self):
        self.client.force_authenticate(user=self.technician)
        url = reverse('equipment:equipment-list-create')
        data = {
            'name': 'New Equipment',
            'type': Equipment.EquipmentType.INSTRUMENT,
            'serial_number': 'NE001'
        }
        response = self.client.post(url, data)
        
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_create_equipment_duplicate_serial(self):
        self.client.force_authenticate(user=self.admin)
        url = reverse('equipment:equipment-list-create')
        data = {
            'name': 'Duplicate Equipment',
            'type': Equipment.EquipmentType.TOOL,
            'serial_number': self.equipment1.serial_number  # Duplicate serial
        }
        response = self.client.post(url, data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_get_equipment_detail(self):
        self.client.force_authenticate(user=self.technician)
        url = reverse('equipment:equipment-detail', kwargs={'pk': self.equipment1.pk})
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['name'] == "Drill Set"
    
    def test_update_equipment_as_admin(self):
        self.client.force_authenticate(user=self.admin)
        url = reverse('equipment:equipment-detail', kwargs={'pk': self.equipment1.pk})
        data = {
            'name': 'Updated Drill Set',
            'description': 'Updated description'
        }
        response = self.client.patch(url, data)
        
        assert response.status_code == status.HTTP_200_OK
        self.equipment1.refresh_from_db()
        assert self.equipment1.name == 'Updated Drill Set'
    
    def test_update_equipment_as_technician(self):
        self.client.force_authenticate(user=self.technician)
        url = reverse('equipment:equipment-detail', kwargs={'pk': self.equipment1.pk})
        data = {'name': 'Updated Drill Set'}
        response = self.client.patch(url, data)
        
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_delete_equipment_as_admin(self):
        equipment_to_delete = EquipmentFactory()
        self.client.force_authenticate(user=self.admin)
        url = reverse('equipment:equipment-detail', kwargs={'pk': equipment_to_delete.pk})
        response = self.client.delete(url)
        
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not Equipment.objects.filter(pk=equipment_to_delete.pk).exists()
    
    def test_delete_equipment_as_technician(self):
        self.client.force_authenticate(user=self.technician)
        url = reverse('equipment:equipment-detail', kwargs={'pk': self.equipment1.pk})
        response = self.client.delete(url)
        
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_simple_equipment_list(self):
        self.client.force_authenticate(user=self.technician)
        url = reverse('equipment:equipment-simple')
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 1  # Only active equipment
        assert 'name' in response.data[0]
        assert 'type' in response.data[0]
        assert 'serial_number' in response.data[0]
        # Should not include description (simple list)
        assert 'description' not in response.data[0]
