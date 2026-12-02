from django.contrib import admin
from .models import Car, MaintenanceBlock
from apps.bookings.models import AuditEvent

@admin.register(Car)
class CarAdmin(admin.ModelAdmin):
    list_display = ['id', 'brand', 'model', 'city', 'daily_rate_uah', 'is_published']
    list_filter = ['city', 'category', 'is_published']
    search_fields = ['brand', 'model']
    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if not change or "daily_rate_uah" in form.changed_data or "deposit_uah" in form.changed_data:
            AuditEvent.objects.create(actor=request.user, action="car_tariff", target=str(obj.pk),
                detail={"daily_rate_uah": str(obj.daily_rate_uah), "deposit_uah": str(obj.deposit_uah)})

@admin.register(MaintenanceBlock)
class MaintenanceBlockAdmin(admin.ModelAdmin):
    list_display = ['id', 'car', 'starts_at', 'ends_at', 'created_by']
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False
