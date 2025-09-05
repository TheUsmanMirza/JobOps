import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models import User
from .factories import AdminUserFactory, SalesAgentFactory, TechnicianFactory


@pytest.mark.django_db
class TestUserModel:
    """Test User model functionality"""
    
    def test_user_creation(self):
        user = TechnicianFactory()
        assert user.username
        assert user.email
        assert user.role == User.Role.TECHNICIAN
        assert user.is_technician
        assert not user.is_admin
        assert not user.is_sales_agent
    
    def test_admin_user_properties(self):
        admin = AdminUserFactory()
        assert admin.is_admin
        assert not admin.is_technician
        assert not admin.is_sales_agent
    
    def test_sales_agent_properties(self):
        sales = SalesAgentFactory()
        assert sales.is_sales_agent
        assert not sales.is_admin
        assert not sales.is_technician
    
    def test_user_str_representation(self):
        user = TechnicianFactory(username="testuser")
        expected = "testuser (Technician)"
        assert str(user) == expected


@pytest.mark.django_db
class TestAuthenticationAPI:
    """Test authentication endpoints"""
    
    def setup_method(self):
        self.client = APIClient()
        self.admin = AdminUserFactory(username="admin", password="testpass123")
        self.technician = TechnicianFactory(username="tech", password="testpass123")
    
    def test_login_success(self):
        url = reverse('accounts:login')
        data = {
            'username': 'admin',
            'password': 'testpass123'
        }
        response = self.client.post(url, data)
        
        assert response.status_code == status.HTTP_200_OK
        assert 'access' in response.data
        assert 'refresh' in response.data
        assert 'user' in response.data
        assert response.data['user']['username'] == 'admin'
    
    def test_login_invalid_credentials(self):
        url = reverse('accounts:login')
        data = {
            'username': 'admin',
            'password': 'wrongpassword'
        }
        response = self.client.post(url, data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_login_missing_credentials(self):
        url = reverse('accounts:login')
        data = {'username': 'admin'}
        response = self.client.post(url, data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_logout_success(self):
        refresh = RefreshToken.for_user(self.admin)
        url = reverse('accounts:logout')
        data = {'refresh': str(refresh)}
        
        self.client.force_authenticate(user=self.admin)
        response = self.client.post(url, data)
        
        assert response.status_code == status.HTTP_200_OK
    
    def test_profile_view(self):
        self.client.force_authenticate(user=self.technician)
        url = reverse('accounts:profile')
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['username'] == 'tech'
        assert response.data['role'] == User.Role.TECHNICIAN
    
    def test_profile_view_unauthenticated(self):
        url = reverse('accounts:profile')
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_change_password_success(self):
        self.client.force_authenticate(user=self.technician)
        url = reverse('accounts:change-password')
        data = {
            'old_password': 'testpass123',
            'new_password': 'newpass123',
            'new_password_confirm': 'newpass123'
        }
        response = self.client.post(url, data)
        
        assert response.status_code == status.HTTP_200_OK
        
        # Verify password was changed
        self.technician.refresh_from_db()
        assert self.technician.check_password('newpass123')
    
    def test_change_password_wrong_old_password(self):
        self.client.force_authenticate(user=self.technician)
        url = reverse('accounts:change-password')
        data = {
            'old_password': 'wrongpassword',
            'new_password': 'newpass123',
            'new_password_confirm': 'newpass123'
        }
        response = self.client.post(url, data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_change_password_mismatch(self):
        self.client.force_authenticate(user=self.technician)
        url = reverse('accounts:change-password')
        data = {
            'old_password': 'testpass123',
            'new_password': 'newpass123',
            'new_password_confirm': 'differentpass123'
        }
        response = self.client.post(url, data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
class TestUserManagementAPI:
    """Test user management endpoints (admin only)"""
    
    def setup_method(self):
        self.client = APIClient()
        self.admin = AdminUserFactory(username="admin")
        self.technician = TechnicianFactory(username="tech")
        self.sales_agent = SalesAgentFactory(username="sales")
    
    def test_list_users_as_admin(self):
        self.client.force_authenticate(user=self.admin)
        url = reverse('accounts:user-list-create')
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) >= 3  # admin, tech, sales
    
    def test_list_users_as_non_admin(self):
        self.client.force_authenticate(user=self.technician)
        url = reverse('accounts:user-list-create')
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_create_user_as_admin(self):
        self.client.force_authenticate(user=self.admin)
        url = reverse('accounts:user-list-create')
        data = {
            'username': 'newuser',
            'email': 'newuser@example.com',
            'first_name': 'New',
            'last_name': 'User',
            'role': User.Role.TECHNICIAN,
            'password': 'testpass123',
            'password_confirm': 'testpass123'
        }
        response = self.client.post(url, data)
        
        assert response.status_code == status.HTTP_201_CREATED
        assert User.objects.filter(username='newuser').exists()
    
    def test_create_user_password_mismatch(self):
        self.client.force_authenticate(user=self.admin)
        url = reverse('accounts:user-list-create')
        data = {
            'username': 'newuser',
            'email': 'newuser@example.com',
            'role': User.Role.TECHNICIAN,
            'password': 'testpass123',
            'password_confirm': 'differentpass123'
        }
        response = self.client.post(url, data)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
    
    def test_create_user_as_non_admin(self):
        self.client.force_authenticate(user=self.technician)
        url = reverse('accounts:user-list-create')
        data = {
            'username': 'newuser',
            'email': 'newuser@example.com',
            'role': User.Role.TECHNICIAN,
            'password': 'testpass123',
            'password_confirm': 'testpass123'
        }
        response = self.client.post(url, data)
        
        assert response.status_code == status.HTTP_403_FORBIDDEN
    
    def test_get_user_detail_as_admin(self):
        self.client.force_authenticate(user=self.admin)
        url = reverse('accounts:user-detail', kwargs={'pk': self.technician.pk})
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data['username'] == 'tech'
    
    def test_update_user_as_admin(self):
        self.client.force_authenticate(user=self.admin)
        url = reverse('accounts:user-detail', kwargs={'pk': self.technician.pk})
        data = {
            'first_name': 'Updated',
            'last_name': 'Name'
        }
        response = self.client.patch(url, data)
        
        assert response.status_code == status.HTTP_200_OK
        self.technician.refresh_from_db()
        assert self.technician.first_name == 'Updated'
    
    def test_delete_user_as_admin(self):
        user_to_delete = TechnicianFactory()
        self.client.force_authenticate(user=self.admin)
        url = reverse('accounts:user-detail', kwargs={'pk': user_to_delete.pk})
        response = self.client.delete(url)
        
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not User.objects.filter(pk=user_to_delete.pk).exists()
