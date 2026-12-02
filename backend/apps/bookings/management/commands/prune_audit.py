from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from apps.bookings.models import AuditEvent, LoginThrottle

class Command(BaseCommand):
    help = "Remove audit entries older than 90 days and expired login counters."
    def handle(self, *args, **options):
        removed, _ = AuditEvent.objects.filter(created_at__lt=timezone.now()-timedelta(days=90)).delete()
        LoginThrottle.objects.filter(window_start__lt=timezone.now()-timedelta(days=1)).delete()
        self.stdout.write(f"Removed audit entries: {removed}")
