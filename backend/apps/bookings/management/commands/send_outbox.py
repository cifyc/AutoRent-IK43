from django.core.management.base import BaseCommand
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from apps.bookings.models import OutboxMessage

class Command(BaseCommand):
    help = "Send pending booking notifications using the configured email backend."
    def handle(self, *args, **options):
        ids = list(OutboxMessage.objects.filter(sent_at__isnull=True).order_by("id").values_list("id", flat=True))
        sent = 0
        for pk in ids:
            with transaction.atomic():
                msg = OutboxMessage.objects.select_for_update().filter(pk=pk, sent_at__isnull=True).select_related("booking").first()
                if msg is None: continue
                title = "Бронювання підтверджено" if msg.event == "confirmed" else "Бронювання скасовано"
                try:
                    result = send_mail(title, f"AutoRent: {title}. Номер: {msg.booking.number}", None, [msg.recipient])
                except Exception as exc:
                    self.stderr.write(f"Message {pk}: {type(exc).__name__}; retained for retry")
                    continue
                if result == 1:
                    msg.sent_at = timezone.now()
                    msg.save(update_fields=["sent_at"])
                    sent += 1
        self.stdout.write(f"Sent: {sent}")
