from uuid import uuid4
from django.conf import settings
from django.db import models
from django.db.models import F, Q


def new_booking_number():
    return uuid4().hex[:16].upper()


class Booking(models.Model):
    class Status(models.TextChoices):
        CONFIRMED = 'confirmed', 'Підтверджено'
        ACTIVE = 'active', 'Активна'
        COMPLETED = 'completed', 'Завершена'
        CANCELLED = 'cancelled', 'Скасована'

    number = models.CharField(max_length=16, unique=True, default=new_booking_number, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='rentals')
    car = models.ForeignKey('catalog.Car', on_delete=models.PROTECT, related_name='bookings')
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.CONFIRMED)
    daily_rate_snapshot_uah = models.DecimalField(max_digits=10, decimal_places=2)
    billable_days = models.PositiveIntegerField()
    total_uah = models.DecimalField(max_digits=12, decimal_places=2)
    deposit_snapshot_uah = models.DecimalField(max_digits=10, decimal_places=2)
    cancel_reason = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(ends_at__gt=F('starts_at')), name='booking_valid_interval')]
        ordering = ['-created_at']
        indexes = [models.Index(fields=['car', 'status', 'starts_at', 'ends_at'], name='booking_overlap_idx')]

    def __str__(self):
        return self.number


class Profile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    phone = models.CharField(max_length=24)

class Favorite(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    car = models.ForeignKey('catalog.Car', on_delete=models.CASCADE)
    class Meta:
        constraints = [models.UniqueConstraint(fields=('user', 'car'), name='unique_favorite')]

class Review(models.Model):
    booking = models.OneToOneField(Booking, on_delete=models.PROTECT)
    rating = models.PositiveSmallIntegerField()
    comment = models.TextField(blank=True, max_length=1000)
    class Meta:
        constraints = [models.CheckConstraint(condition=Q(rating__gte=1, rating__lte=5), name='rating_range')]

class AuditEvent(models.Model):
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    action = models.CharField(max_length=40)
    target = models.CharField(max_length=100)
    detail = models.JSONField(default=dict)

class OutboxMessage(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.PROTECT)
    recipient = models.EmailField()
    event = models.CharField(max_length=20)
    created_at = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(blank=True, null=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=('booking', 'event'), name='unique_booking_message')]

class LoginThrottle(models.Model):
    key = models.CharField(max_length=64, unique=True)
    attempts = models.PositiveIntegerField(default=0)
    window_start = models.DateTimeField()
