import pytest
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status


@pytest.mark.django_db
class TestDockerDeployment:
    """Test basic functionality for Docker deployment"""
    
    def setup_method(self):
        self.client = APIClient()
    
    def test_health_check_endpoint(self):
        """Test that the application responds to health checks"""
        # Test login endpoint as health check
        url = reverse('accounts:login')
        response = self.client.get(url)
        
        # Should return 405 Method Not Allowed (GET not allowed, but endpoint exists)
        assert response.status_code == status.HTTP_405_METHOD_NOT_ALLOWED
    
    def test_api_schema_endpoint(self):
        """Test that API schema endpoint is accessible"""
        url = reverse('schema')
        response = self.client.get(url)
        
        # Should return 200 OK
        assert response.status_code == status.HTTP_200_OK
    
    def test_static_files_collection(self):
        """Test that static files can be collected"""
        from django.core.management import call_command
        from django.conf import settings
        
        # This should not raise an exception
        call_command('collectstatic', '--noinput', verbosity=0)
        
        # Check that static root exists
        import os
        assert os.path.exists(settings.STATIC_ROOT)
    
    def test_database_connection(self):
        """Test that database connection works"""
        from django.db import connection
        
        # Test database connection
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
            assert result[0] == 1
    
    def test_environment_variables(self):
        """Test that environment variables are properly configured"""
        from django.conf import settings
        
        # Test that required settings are present
        assert hasattr(settings, 'SECRET_KEY')
        assert hasattr(settings, 'DATABASES')
        assert hasattr(settings, 'ALLOWED_HOSTS')
        
        # Test that database is configured
        assert 'default' in settings.DATABASES
        assert settings.DATABASES['default']['ENGINE'] in [
            'django.db.backends.postgresql',
            'django.db.backends.sqlite3'
        ]
