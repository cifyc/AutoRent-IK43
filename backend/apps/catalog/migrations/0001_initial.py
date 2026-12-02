from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name="Car", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("brand", models.CharField(max_length=80)),
            ("model", models.CharField(max_length=80)),
            ("category", models.CharField(max_length=40)),
            ("city", models.CharField(max_length=80)),
            ("seats", models.PositiveSmallIntegerField(default=5)),
            ("image_url", models.URLField(blank=True)),
            ("daily_rate_uah", models.DecimalField(decimal_places=2, max_digits=10)),
            ("deposit_uah", models.DecimalField(decimal_places=2, default=0, max_digits=10)),
            ("is_published", models.BooleanField(default=True)),
        ], options={"constraints": [
            models.CheckConstraint(condition=models.Q(daily_rate_uah__gte=0), name="car_nonnegative_rate"),
            models.CheckConstraint(condition=models.Q(deposit_uah__gte=0), name="car_nonnegative_deposit"),
            models.CheckConstraint(condition=models.Q(seats__gte=1), name="car_seats_positive"),
        ]}),
        migrations.CreateModel(name="MaintenanceBlock", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("starts_at", models.DateTimeField()),
            ("ends_at", models.DateTimeField()),
            ("reason", models.CharField(blank=True, max_length=255)),
            ("car", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="maintenance_blocks", to="catalog.car")),
            ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to=settings.AUTH_USER_MODEL)),
        ], options={"constraints": [models.CheckConstraint(condition=models.Q(ends_at__gt=models.F("starts_at")), name="maintenance_valid_interval")]}),
    ]
