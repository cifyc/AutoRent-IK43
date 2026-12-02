from datetime import timedelta
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core import mail
from django.core.management import call_command
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase, APIClient
from apps.catalog.models import Car
from .models import Booking, AuditEvent, OutboxMessage, Profile

class ApiTests(APITestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user("client",email="client@example.com",password="long-unique-password")
        self.other=get_user_model().objects.create_user("other")
        self.manager=get_user_model().objects.create_user("manager",is_staff=True)
        self.car=Car.objects.create(brand="Toyota",model="Corolla",city="Київ",category="Седан",daily_rate_uah=1200,deposit_uah=5000)
        self.start=timezone.now()+timedelta(days=5)
        self.end=self.start+timedelta(hours=49)
        self.period={"starts_at":self.start.isoformat(),"ends_at":self.end.isoformat()}
        self.payload={"car_id":self.car.pk,**self.period,"terms_accepted":True}
    def create_booking(self):
        self.client.force_authenticate(self.user)
        r=self.client.post("/api/bookings/",self.payload,format="json")
        self.assertEqual(r.status_code,201,r.data)
        return r.data["id"]
    def test_catalog(self):
        Car.objects.create(brand="Hidden",model="X",city="Київ",category="Седан",daily_rate_uah=10,is_published=False)
        r=self.client.get("/api/cars/",{"city":"Київ","search":"Toyota","max_price":"1300"})
        self.assertEqual(r.status_code,200)
        self.assertEqual([x["id"] for x in r.data],[self.car.pk])
        self.assertEqual(self.client.get(f"/api/cars/{self.car.pk}/").status_code,200)
    def test_invalid_filter(self):
        self.assertEqual(self.client.get("/api/cars/",{"min_price":"200","max_price":"100"}).status_code,400)
    def test_quote_and_conflict(self):
        url=f"/api/cars/{self.car.pk}/quote/"
        r=self.client.get(url,self.period)
        self.assertEqual(r.status_code,200)
        self.assertTrue(r.data["available"])
        self.assertEqual(r.data["total_uah"],"3600.00")
        self.create_booking()
        self.assertFalse(self.client.get(url,self.period).data["available"])
        self.assertEqual(self.client.post("/api/bookings/",self.payload,format="json").status_code,409)
        self.assertEqual(self.client.get("/api/cars/",self.period).data,[])
    def test_guest_denied(self):
        self.assertEqual(self.client.post("/api/bookings/",self.payload,format="json").status_code,403)
    def test_terms_required(self):
        self.client.force_authenticate(self.user)
        self.assertEqual(self.client.post("/api/bookings/",{**self.payload,"terms_accepted":False},format="json").status_code,400)
    def test_owner_isolation(self):
        pk=self.create_booking()
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get("/api/bookings/my/").data,[])
        self.assertEqual(self.client.post(f"/api/bookings/{pk}/cancel/").status_code,404)
        self.assertEqual(self.client.post(f"/api/bookings/{pk}/activate/").status_code,403)
    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_cancel_audit_outbox(self):
        pk=self.create_booking()
        self.assertEqual(self.client.post(f"/api/bookings/{pk}/cancel/").status_code,200)
        self.assertEqual(AuditEvent.objects.filter(target=str(pk)).count(),2)
        self.assertEqual(OutboxMessage.objects.filter(booking_id=pk).count(),2)
        call_command("send_outbox")
        call_command("send_outbox")
        self.assertEqual(len(mail.outbox),2)
        self.assertEqual(OutboxMessage.objects.filter(sent_at__isnull=True).count(),0)
    def test_manager_review(self):
        pk=self.create_booking()
        self.assertEqual(self.client.post(f"/api/bookings/{pk}/review/",{"rating":5}).status_code,400)
        self.client.force_authenticate(self.manager)
        self.assertEqual(self.client.post(f"/api/bookings/{pk}/activate/").status_code,200)
        self.assertEqual(self.client.post(f"/api/bookings/{pk}/complete/").status_code,200)
        self.client.force_authenticate(self.user)
        self.assertEqual(self.client.post(f"/api/bookings/{pk}/review/",{"rating":5}).status_code,201)
        self.assertEqual(self.client.post(f"/api/bookings/{pk}/review/",{"rating":4}).status_code,409)
    def test_favorites(self):
        self.client.force_authenticate(self.user)
        url=f"/api/favorites/{self.car.pk}/"
        self.assertEqual(self.client.post(url).status_code,200)
        self.client.post(url)
        self.assertEqual(len(self.client.get("/api/favorites/").data),1)
        self.assertEqual(self.client.delete(url).status_code,204)
        self.assertEqual(self.client.get("/api/favorites/").data,[])
    def test_maintenance(self):
        self.client.force_authenticate(self.manager)
        r=self.client.post("/api/maintenance/",{"car_id":self.car.pk,**self.period,"reason":"ТО"},format="json")
        self.assertEqual(r.status_code,201,r.data)
        self.client.force_authenticate(self.user)
        self.assertEqual(self.client.post("/api/bookings/",self.payload,format="json").status_code,409)
    def test_registration_csrf_login_logout(self):
        client=APIClient(enforce_csrf_checks=True)
        data={"username":"newuser","email":"new@example.com","phone":"+380671234567","password":"unique-test-pass-537!"}
        self.assertEqual(client.post("/api/register/",data,format="json").status_code,403)
        client.get("/api/session/")
        def post(path,data=None):
            return client.post(path,data or {},format="json",HTTP_X_CSRFTOKEN=client.cookies["csrftoken"].value)
        self.assertEqual(post("/api/register/",data).status_code,201)
        self.assertTrue(Profile.objects.filter(user__username="newuser").exists())
        self.assertEqual(post("/api/logout/").status_code,200)
        self.assertEqual(post("/api/login/",{"username":"newuser","password":data["password"]}).status_code,200)
    def test_login_throttle(self):
        for _ in range(5):
            self.assertEqual(self.client.post("/api/login/",{"username":"client","password":"wrong"},format="json").status_code,400)
        self.assertEqual(self.client.post("/api/login/",{"username":"client","password":"wrong"},format="json").status_code,429)
    def test_health(self):
        self.assertEqual(self.client.get("/api/health/").data,{"status":"ok"})
