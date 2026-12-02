from django.contrib import admin
from .models import Booking

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ['number', 'user', 'car', 'status', 'starts_at', 'ends_at', 'total_uah']
    list_filter = ['status']
    search_fields = ['number', 'user__username']
    readonly_fields = [
        'number', 'user', 'car', 'starts_at', 'ends_at',
        'daily_rate_snapshot_uah', 'billable_days', 'total_uah',
        'deposit_snapshot_uah', 'created_at', 'status',
    ]
    def has_add_permission(self, request):
        return False
    def has_delete_permission(self, request, obj=None):
        return False
    def has_change_permission(self, request, obj=None):
        return False

from .models import AuditEvent, OutboxMessage, Review
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth import get_user_model

@admin.register(AuditEvent)
class AuditEventAdmin(admin.ModelAdmin):
    list_display = ["created_at", "actor", "action", "target"]
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False

@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ["booking", "rating"]
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False

User = get_user_model()
admin.site.unregister(User)
@admin.register(User)
class AuditedUserAdmin(UserAdmin):
    def has_add_permission(self, request):
        return request.user.is_superuser
    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser
    def has_delete_permission(self, request, obj=None):
        return False
    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if not change or {"is_staff", "is_superuser", "is_active"} & set(form.changed_data):
            AuditEvent.objects.create(actor=request.user, action="account_access", target=str(obj.pk),
                detail={"is_staff": obj.is_staff, "is_superuser": obj.is_superuser, "is_active": obj.is_active})
