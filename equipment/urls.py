from django.urls import path
from . import views

app_name = 'equipment'

urlpatterns = [
    path('', views.EquipmentListCreateView.as_view(), name='equipment-list-create'),
    path('<int:pk>/', views.EquipmentDetailView.as_view(), name='equipment-detail'),
    path('simple/', views.equipment_list_simple, name='equipment-simple'),
]
