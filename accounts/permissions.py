from rest_framework import permissions


class IsAdmin(permissions.BasePermission):
    """Permission class for Admin users only"""
    
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.is_admin


class IsAdminOrSalesAgent(permissions.BasePermission):
    """Permission class for Admin or SalesAgent users"""
    
    def has_permission(self, request, view):
        return (request.user.is_authenticated and 
                (request.user.is_admin or request.user.is_sales_agent))


class IsAssignedTechnician(permissions.BasePermission):
    """Permission class to check if user is the assigned technician for a job"""
    
    def has_object_permission(self, request, view, obj):
        # For Job objects
        if hasattr(obj, 'assigned_to'):
            return request.user == obj.assigned_to
        # For JobTask objects
        elif hasattr(obj, 'job') and hasattr(obj.job, 'assigned_to'):
            return request.user == obj.job.assigned_to
        return False


class CanUpdateJobProgress(permissions.BasePermission):
    """Permission class for updating job progress - only assigned technicians"""
    
    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        
        # Only assigned technicians can update progress
        if hasattr(obj, 'assigned_to'):
            return request.user == obj.assigned_to
        elif hasattr(obj, 'job') and hasattr(obj.job, 'assigned_to'):
            return request.user == obj.job.assigned_to
        return False
