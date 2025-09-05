from django.contrib import admin
from .models import Job, JobTask


class JobTaskInline(admin.TabularInline):
    model = JobTask
    extra = 0
    fields = ('title', 'description', 'status', 'order', 'completed_at')
    readonly_fields = ('completed_at',)


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ('title', 'client_name', 'status', 'priority', 'assigned_to', 'scheduled_date', 'overdue')
    list_filter = ('status', 'priority', 'overdue', 'created_at', 'scheduled_date')
    search_fields = ('title', 'client_name', 'description')
    list_editable = ('status', 'priority')
    readonly_fields = ('overdue', 'created_at', 'updated_at')
    inlines = [JobTaskInline]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('created_by', 'assigned_to')


@admin.register(JobTask)
class JobTaskAdmin(admin.ModelAdmin):
    list_display = ('title', 'job', 'status', 'order', 'completed_at')
    list_filter = ('status', 'job__status', 'created_at')
    search_fields = ('title', 'job__title', 'description')
    list_editable = ('status', 'order')
    readonly_fields = ('completed_at', 'created_at', 'updated_at')
    filter_horizontal = ('required_equipment',)