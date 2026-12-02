from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [("bookings", "0001_initial")]
    operations = [
        migrations.CreateModel(name="Profile", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("phone", models.CharField(max_length=24)),
            ("user", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, to=settings.AUTH_USER_MODEL)),
        ]),
        migrations.CreateModel(name="Favorite", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to=settings.AUTH_USER_MODEL)),
            ("car", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="catalog.car")),
        ], options={"constraints": [models.UniqueConstraint(fields=("user", "car"), name="unique_favorite")]}),
        migrations.CreateModel(name="Review", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("rating", models.PositiveSmallIntegerField()),
            ("comment", models.TextField(blank=True, max_length=1000)),
            ("booking", models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, to="bookings.booking")),
        ], options={"constraints": [models.CheckConstraint(condition=models.Q(rating__gte=1, rating__lte=5), name="rating_range")]}),
        migrations.CreateModel(name="AuditEvent", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
            ("action", models.CharField(max_length=40)),
            ("target", models.CharField(max_length=100)),
            ("detail", models.JSONField(default=dict)),
            ("actor", models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
        ]),
        migrations.CreateModel(name="OutboxMessage", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("recipient", models.EmailField(max_length=254)),
            ("event", models.CharField(max_length=20)),
            ("created_at", models.DateTimeField(auto_now_add=True)),
            ("sent_at", models.DateTimeField(blank=True, null=True)),
            ("booking", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to="bookings.booking")),
        ], options={"constraints": [models.UniqueConstraint(fields=("booking", "event"), name="unique_booking_message")]}),
        migrations.CreateModel(name="LoginThrottle", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("key", models.CharField(max_length=64, unique=True)),
            ("attempts", models.PositiveIntegerField(default=0)),
            ("window_start", models.DateTimeField()),
        ]),
        migrations.AddIndex(model_name="booking", index=models.Index(fields=["car", "status", "starts_at", "ends_at"], name="booking_overlap_idx")),
    ]
