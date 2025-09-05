from rest_framework import generics, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from .models import Equipment
from .serializers import EquipmentSerializer, EquipmentListSerializer
from accounts.permissions import IsAdmin


class EquipmentListCreateView(generics.ListCreateAPIView):
    """List all equipment or create new equipment (admin only for create)"""
    queryset = Equipment.objects.filter(is_active=True)
    serializer_class = EquipmentSerializer
    
    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAdmin()]
        return [permissions.IsAuthenticated()]


class EquipmentDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update or delete equipment (admin only for modify)"""
    queryset = Equipment.objects.all()
    serializer_class = EquipmentSerializer
    
    def get_permissions(self):
        if self.request.method in ['PUT', 'PATCH', 'DELETE']:
            return [IsAdmin()]
        return [permissions.IsAuthenticated()]


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def equipment_list_simple(request):
    """Simple equipment list for dropdowns and selections"""
    equipment = Equipment.objects.filter(is_active=True)
    serializer = EquipmentListSerializer(equipment, many=True)
    return Response(serializer.data)