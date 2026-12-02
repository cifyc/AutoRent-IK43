from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import apps.bookings.models

class Migration(migrations.Migration):
    initial = True
    dependencies = [("catalog", "0001_initial"), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name="Booking", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("number", models.CharField(default=apps.bookings.models.new_booking_number, editable=False, max_length=16, unique=True)),
            ("starts_at", models.DateTimeField()),
            ("ends_at", models.DateTimeField()),
            ("status", models.CharField(choices=[("confirmed", "Підтверджено"), ("active", "Активна"), ("completed", "Завершена"), ("cancelled", "Скасована")], default="confirmed", max_length=12)),
            ("daily_rate_snapshot_uah", models.DecimalField(decimal_places=2, max_digits=10)),
            ("billable_days", models.PositiveIntegerField()),
            ("total_uah", models.DecimalField(decimal_places=2, max_digits=12)),
            ("deposit_snapshot_uah", models.DecimalField(decimal_places=2, max_digits=10)),
            ("cancel_reason", models.CharField(blank=True, max_length=255)),
            ("created_at", models.DateTimeField(auto_now_add=True)),
            ("car", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="bookings", to="catalog.car")),
            ("user", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="rentals", to=settings.AUTH_USER_MODEL)),
        ], options={"ordering": ["-created_at"], "constraints": [models.CheckConstraint(condition=models.Q(ends_at__gt=models.F("starts_at")), name="booking_valid_interval")]}),
    ]
