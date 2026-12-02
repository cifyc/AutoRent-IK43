from django.db.models import Q, Exists, OuterRef
from rest_framework import serializers, viewsets
from rest_framework.permissions import AllowAny
from rest_framework.exceptions import ValidationError
from .models import Car, MaintenanceBlock
from .serializers import CarSerializer
from apps.bookings.models import Booking

class CatalogFilters(serializers.Serializer):
    city = serializers.CharField(required=False, allow_blank=True)
    category = serializers.CharField(required=False, allow_blank=True)
    search = serializers.CharField(required=False, allow_blank=True)
    min_price = serializers.DecimalField(required=False, min_value=0, max_digits=10, decimal_places=2)
    max_price = serializers.DecimalField(required=False, min_value=0, max_digits=10, decimal_places=2)
    starts_at = serializers.DateTimeField(required=False)
    ends_at = serializers.DateTimeField(required=False)
    def validate(self, values):
        if ("starts_at" in values) != ("ends_at" in values):
            raise ValidationError("Вкажіть обидві дати.")
        if "starts_at" in values and values["ends_at"] <= values["starts_at"]:
            raise ValidationError("Кінець має бути пізніше початку.")
        if "min_price" in values and "max_price" in values and values["min_price"] > values["max_price"]:
            raise ValidationError("Мінімальна ціна не може перевищувати максимальну.")
        return values

class CarViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = CarSerializer
    permission_classes = [AllowAny]
    queryset = Car.objects.filter(is_published=True).order_by('id')

    def get_queryset(self):
        qs = super().get_queryset()
        if self.action == "retrieve":
            return qs
        filters = CatalogFilters(data=self.request.query_params)
        filters.is_valid(raise_exception=True)
        v = filters.validated_data
        if v.get("city"): qs = qs.filter(city__iexact=v["city"])
        if v.get("category"): qs = qs.filter(category__iexact=v["category"])
        if v.get("search"): qs = qs.filter(Q(brand__icontains=v["search"]) | Q(model__icontains=v["search"]))
        if "min_price" in v: qs = qs.filter(daily_rate_uah__gte=v["min_price"])
        if "max_price" in v: qs = qs.filter(daily_rate_uah__lte=v["max_price"])
        if "starts_at" in v:
            interval = dict(car_id=OuterRef("pk"), starts_at__lt=v["ends_at"], ends_at__gt=v["starts_at"])
            qs = qs.filter(~Exists(Booking.objects.filter(status__in=["confirmed", "active"], **interval)), ~Exists(MaintenanceBlock.objects.filter(**interval)))
        return qs
