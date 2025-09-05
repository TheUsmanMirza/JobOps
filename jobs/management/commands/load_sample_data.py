from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from accounts.models import User
from equipment.models import Equipment
from jobs.models import Job, JobTask


class Command(BaseCommand):
    help = 'Load sample data for JobOps system'

    def handle(self, *args, **options):
        self.stdout.write('Loading sample data...')
        
        # Create sample users
        admin_user, _ = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@jobops.com',
                'first_name': 'Admin',
                'last_name': 'User',
                'role': User.Role.ADMIN,
                'is_staff': True,
                'is_superuser': True
            }
        )
        admin_user.set_password('admin123')
        admin_user.save()
        
        sales_agent, _ = User.objects.get_or_create(
            username='sales_agent',
            defaults={
                'email': 'sales@jobops.com',
                'first_name': 'Sales',
                'last_name': 'Agent',
                'role': User.Role.SALES_AGENT
            }
        )
        sales_agent.set_password('sales123')
        sales_agent.save()
        
        technician1, _ = User.objects.get_or_create(
            username='tech1',
            defaults={
                'email': 'tech1@jobops.com',
                'first_name': 'John',
                'last_name': 'Technician',
                'role': User.Role.TECHNICIAN
            }
        )
        technician1.set_password('tech123')
        technician1.save()
        
        technician2, _ = User.objects.get_or_create(
            username='tech2',
            defaults={
                'email': 'tech2@jobops.com',
                'first_name': 'Jane',
                'last_name': 'Smith',
                'role': User.Role.TECHNICIAN
            }
        )
        technician2.set_password('tech123')
        technician2.save()
        
        self.stdout.write('✓ Created sample users')
        
        # Create sample equipment
        equipment_data = [
            {'name': 'Drill Set', 'type': Equipment.EquipmentType.TOOL, 'serial_number': 'DR001'},
            {'name': 'Multimeter', 'type': Equipment.EquipmentType.INSTRUMENT, 'serial_number': 'MM001'},
            {'name': 'Safety Helmet', 'type': Equipment.EquipmentType.SAFETY, 'serial_number': 'SH001'},
            {'name': 'Service Van', 'type': Equipment.EquipmentType.VEHICLE, 'serial_number': 'SV001'},
            {'name': 'Wire Strippers', 'type': Equipment.EquipmentType.TOOL, 'serial_number': 'WS001'},
            {'name': 'Voltage Tester', 'type': Equipment.EquipmentType.INSTRUMENT, 'serial_number': 'VT001'},
        ]
        
        equipment_objects = []
        for eq_data in equipment_data:
            equipment, created = Equipment.objects.get_or_create(
                serial_number=eq_data['serial_number'],
                defaults=eq_data
            )
            equipment_objects.append(equipment)
        
        self.stdout.write('✓ Created sample equipment')
        
        # Create sample jobs
        now = timezone.now()
        
        # Job 1: Pending installation
        job1, created = Job.objects.get_or_create(
            title='HVAC Installation - Office Building',
            defaults={
                'description': 'Install new HVAC system in the main office building',
                'client_name': 'ABC Corporation',
                'status': Job.Status.PENDING,
                'priority': Job.Priority.HIGH,
                'created_by': sales_agent,
                'assigned_to': technician1,
                'scheduled_date': now + timedelta(days=2)
            }
        )
        
        if created:
            # Add tasks for job1
            task1 = JobTask.objects.create(
                job=job1,
                title='Site Inspection',
                description='Inspect the installation site and measure requirements',
                order=1
            )
            task1.required_equipment.add(equipment_objects[1])  # Multimeter
            
            task2 = JobTask.objects.create(
                job=job1,
                title='Equipment Installation',
                description='Install the HVAC equipment and connect all systems',
                order=2
            )
            task2.required_equipment.add(equipment_objects[0], equipment_objects[4])  # Drill Set, Wire Strippers
            
            task3 = JobTask.objects.create(
                job=job1,
                title='System Testing',
                description='Test all systems and ensure proper operation',
                order=3
            )
            task3.required_equipment.add(equipment_objects[1], equipment_objects[5])  # Multimeter, Voltage Tester
        
        # Job 2: In progress maintenance
        job2, created = Job.objects.get_or_create(
            title='Electrical Maintenance - Warehouse',
            defaults={
                'description': 'Routine electrical maintenance and safety checks',
                'client_name': 'XYZ Logistics',
                'status': Job.Status.IN_PROGRESS,
                'priority': Job.Priority.MEDIUM,
                'created_by': sales_agent,
                'assigned_to': technician2,
                'scheduled_date': now - timedelta(days=1)
            }
        )
        
        if created:
            # Add tasks for job2
            task1 = JobTask.objects.create(
                job=job2,
                title='Safety Inspection',
                description='Inspect all electrical panels and connections',
                status=JobTask.Status.COMPLETED,
                order=1,
                completed_at=now - timedelta(hours=2)
            )
            task1.required_equipment.add(equipment_objects[2], equipment_objects[5])  # Safety Helmet, Voltage Tester
            
            task2 = JobTask.objects.create(
                job=job2,
                title='Panel Maintenance',
                description='Clean and maintain electrical panels',
                status=JobTask.Status.IN_PROGRESS,
                order=2
            )
            task2.required_equipment.add(equipment_objects[0], equipment_objects[2])  # Drill Set, Safety Helmet
        
        # Job 3: Urgent repair
        job3, created = Job.objects.get_or_create(
            title='Emergency Generator Repair',
            defaults={
                'description': 'Emergency repair of backup generator system',
                'client_name': 'City Hospital',
                'status': Job.Status.PENDING,
                'priority': Job.Priority.URGENT,
                'created_by': admin_user,
                'assigned_to': technician1,
                'scheduled_date': now + timedelta(hours=4)
            }
        )
        
        if created:
            # Add tasks for job3
            task1 = JobTask.objects.create(
                job=job3,
                title='Diagnostic Check',
                description='Diagnose the generator malfunction',
                order=1
            )
            task1.required_equipment.add(equipment_objects[1], equipment_objects[5])  # Multimeter, Voltage Tester
            
            task2 = JobTask.objects.create(
                job=job3,
                title='Parts Replacement',
                description='Replace faulty components',
                order=2
            )
            task2.required_equipment.add(equipment_objects[0], equipment_objects[4])  # Drill Set, Wire Strippers
        
        # Job 4: Overdue job (for testing overdue functionality)
        job4, created = Job.objects.get_or_create(
            title='Lighting System Upgrade',
            defaults={
                'description': 'Upgrade old lighting system to LED',
                'client_name': 'Green Office Complex',
                'status': Job.Status.IN_PROGRESS,
                'priority': Job.Priority.LOW,
                'created_by': sales_agent,
                'assigned_to': technician2,
                'scheduled_date': now - timedelta(days=3),
                'overdue': True
            }
        )
        
        self.stdout.write('✓ Created sample jobs with tasks')
        
        self.stdout.write(
            self.style.SUCCESS('Sample data loaded successfully!')
        )
        self.stdout.write('')
        self.stdout.write('Sample login credentials:')
        self.stdout.write('Admin: admin / admin123')
        self.stdout.write('Sales Agent: sales_agent / sales123')
        self.stdout.write('Technician 1: tech1 / tech123')
        self.stdout.write('Technician 2: tech2 / tech123')
