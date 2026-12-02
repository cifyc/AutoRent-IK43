"""HTTP integration endpoints; all state changes require session/CSRF or explicit staff permissions."""
from datetime import timedelta
from hashlib import sha256
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction, IntegrityError
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from django.views.decorators.http import require_http_methods
from django.http import JsonResponse
from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError
from apps.catalog.models import Car, MaintenanceBlock
from apps.catalog.serializers import CarSerializer
from apps.bookings.models import Booking, Profile, Favorite, Review, LoginThrottle, AuditEvent
from apps.bookings.services import BookingService
from autorent_core.rules import Period, PricingPolicy, ensure_future
from autorent_core.exceptions import AutoRentError, BookingConflict
import json

User = get_user_model()

def user_data(user):
    if not user.is_authenticated:
        return {"authenticated": False}
    return {"authenticated": True, "username": user.username, "is_staff": user.is_staff, "is_superuser": user.is_superuser}

@ensure_csrf_cookie
@require_http_methods(["GET"])
def session(request):
    return JsonResponse(user_data(request.user))

class Registration(serializers.Serializer):
    username = serializers.RegexField(r"^[\w.@+-]+$", max_length=150)
    email = serializers.EmailField()
    phone = serializers.RegexField(r"^\+?[0-9 ()-]{7,24}$", max_length=24)
    password = serializers.CharField(write_only=True, max_length=128, trim_whitespace=False)

class Credentials(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(max_length=128, trim_whitespace=False)

def body(request):
    try:
        data = json.loads(request.body)
        return data if isinstance(data, dict) else {}
    except (ValueError, UnicodeDecodeError):
        return {}

@csrf_protect
@require_http_methods(["POST"])
def register(request):
    s = Registration(data=body(request))
    if not s.is_valid():
        return JsonResponse(s.errors, status=400)
    data = s.validated_data
    candidate = User(username=data["username"], email=data["email"])
    try:
        validate_password(data["password"], candidate)
    except DjangoValidationError as exc:
        return JsonResponse({"password": exc.messages}, status=400)
    try:
        with transaction.atomic():
            user = User.objects.create_user(username=data["username"], email=data["email"], password=data["password"])
            Profile.objects.create(user=user, phone=data["phone"])
    except IntegrityError:
        return JsonResponse({"detail": "Ім'я користувача вже зайняте."}, status=400)
    login(request, user)
    return JsonResponse(user_data(user), status=201)

@csrf_protect
@require_http_methods(["POST"])
def sign_in(request):
    s = Credentials(data=body(request))
    if not s.is_valid():
        return JsonResponse(s.errors, status=400)
    name, password = s.validated_data["username"], s.validated_data["password"]
    key = sha256(name.casefold().encode()).hexdigest()
    now = timezone.now()
    with transaction.atomic():
        throttle, _ = LoginThrottle.objects.select_for_update().get_or_create(key=key, defaults={"window_start": now})
        if now - throttle.window_start >= timedelta(minutes=15):
            throttle.attempts, throttle.window_start = 0, now
        if throttle.attempts >= 5:
            return JsonResponse({"detail": "Забагато спроб. Повторіть через 15 хвилин."}, status=429)
        user = authenticate(request, username=name, password=password)
        if user is None:
            throttle.attempts += 1
            throttle.save()
            return JsonResponse({"detail": "Невірні облікові дані."}, status=400)
        throttle.delete()
    login(request, user)
    return JsonResponse(user_data(user))

@csrf_protect
@require_http_methods(["POST"])
def sign_out(request):
    logout(request)
    return JsonResponse({"authenticated": False})

class RentalPeriod(serializers.Serializer):
    starts_at = serializers.DateTimeField()
    ends_at = serializers.DateTimeField()
    def validate(self, attrs):
        try:
            ensure_future(Period(attrs["starts_at"], attrs["ends_at"]), timezone.now())
        except AutoRentError as exc:
            raise ValidationError(str(exc)) from exc
        return attrs

@api_view(["GET"])
@permission_classes([AllowAny])
def quote(request, pk):
    car = get_object_or_404(Car, pk=pk, is_published=True)
    s = RentalPeriod(data=request.query_params)
    s.is_valid(raise_exception=True)
    start, end = s.validated_data["starts_at"], s.validated_data["ends_at"]
    available = not (
        Booking.objects.filter(car=car, status__in=["confirmed", "active"], starts_at__lt=end, ends_at__gt=start).exists()
        or MaintenanceBlock.objects.filter(car=car, starts_at__lt=end, ends_at__gt=start).exists()
    )
    q = PricingPolicy().quote(Period(start, end), car.daily_rate_uah, car.deposit_uah)
    return Response({"available": available, "billable_days": q.days, "total_uah": str(q.total_uah), "deposit_uah": str(q.deposit_uah)})

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def favorites(request):
    cars = Car.objects.filter(is_published=True, favorite__user=request.user).order_by("id")
    return Response(CarSerializer(cars, many=True).data)

@api_view(["POST", "DELETE"])
@permission_classes([IsAuthenticated])
def favorite(request, pk):
    if request.method == "DELETE":
        Favorite.objects.filter(user=request.user, car_id=pk).delete()
        return Response(status=204)
    car = get_object_or_404(Car, pk=pk, is_published=True)
    Favorite.objects.get_or_create(user=request.user, car=car)
    return Response({"favorite": True})

class ReviewInput(serializers.Serializer):
    rating = serializers.IntegerField(min_value=1, max_value=5)
    comment = serializers.CharField(max_length=1000, required=False, allow_blank=True, default="")

@api_view(["POST"])
@permission_classes([IsAuthenticated])
@transaction.atomic
def review(request, pk):
    booking = get_object_or_404(Booking.objects.select_for_update(), pk=pk, user=request.user)
    if booking.status != Booking.Status.COMPLETED:
        raise ValidationError("Оцінка доступна лише після завершення оренди.")
    s = ReviewInput(data=request.data)
    s.is_valid(raise_exception=True)
    obj, created = Review.objects.get_or_create(booking=booking, defaults=s.validated_data)
    if not created:
        return Response({"detail": "Оцінка вже існує."}, status=409)
    return Response({"rating": obj.rating, "comment": obj.comment}, status=201)

class MaintenanceInput(RentalPeriod):
    car_id = serializers.IntegerField(min_value=1)
    reason = serializers.CharField(max_length=255, allow_blank=True, default="")

@api_view(["POST"])
@permission_classes([IsAdminUser])
def maintenance(request):
    s = MaintenanceInput(data=request.data)
    s.is_valid(raise_exception=True)
    try:
        obj = BookingService().create_maintenance(manager=request.user, **s.validated_data)
    except BookingConflict as exc:
        return Response({"detail": str(exc)}, status=409)
    except AutoRentError as exc:
        raise ValidationError(str(exc)) from exc
    return Response({"id": obj.pk}, status=201)

@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
    from django.db import connection
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
        cursor.fetchone()
    return Response({"status": "ok"})
