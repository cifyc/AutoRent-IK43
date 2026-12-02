from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from datetime import timedelta
from unittest import skipUnless
from django.contrib.auth import get_user_model
from django.db import connection, close_old_connections, connections
from django.test import TransactionTestCase
from django.utils import timezone
from apps.catalog.models import Car
from autorent_core.exceptions import BookingConflict
from .models import Booking
from .services import BookingService

@skipUnless(connection.vendor == "postgresql", "PostgreSQL row locking required")
class ConcurrencyTests(TransactionTestCase):
    def test_twenty_parallel_requests(self):
        user=get_user_model().objects.create_user("parallel")
        car=Car.objects.create(brand="Test",model="Car",category="SUV",city="Київ",daily_rate_uah=1000)
        start=timezone.now()+timedelta(days=4)
        end=start+timedelta(days=1)
        barrier=Barrier(20,timeout=30)
        def attempt(_):
            close_old_connections()
            try:
                actor=get_user_model().objects.get(pk=user.pk)
                barrier.wait()
                try:
                    BookingService().create(user=actor,car_id=car.pk,starts_at=start,ends_at=end)
                    return "created"
                except BookingConflict:
                    return "conflict"
            finally:
                connections.close_all()
        with ThreadPoolExecutor(max_workers=20) as pool:
            results=list(pool.map(attempt,range(20)))
        self.assertEqual(results.count("created"),1)
        self.assertEqual(results.count("conflict"),19)
        self.assertEqual(Booking.objects.filter(car=car).count(),1)
