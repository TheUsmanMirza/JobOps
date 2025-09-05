import pytest
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status


@pytest.mark.django_db
class TestSwaggerDocumentation:
    """Test Swagger/OpenAPI documentation generation"""
    
    def setup_method(self):
        self.client = APIClient()
    
    def test_openapi_schema_accessible(self):
        """Test that OpenAPI schema is accessible"""
        url = reverse('schema')
        response = self.client.get(url)
        
        # Should return 200 OK
        assert response.status_code == status.HTTP_200_OK
        
        # Should return OpenAPI content
        assert 'application/vnd.oai.openapi' in response.get('Content-Type', '')
    
    def test_schema_contains_main_endpoints(self):
        """Test that schema contains our main API endpoints"""
        url = reverse('schema')
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        
        # Check that schema contains our main endpoints
        schema_content = response.content.decode('utf-8')
        assert '/api/auth/login/' in schema_content
        assert '/api/jobs/' in schema_content
        assert '/api/equipment/' in schema_content
    
    def test_schema_has_security_definitions(self):
        """Test that schema includes JWT security definitions"""
        url = reverse('schema')
        response = self.client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        
        # Check for JWT security scheme
        schema_content = response.content.decode('utf-8')
        assert 'BearerAuth' in schema_content or 'bearerAuth' in schema_content
