from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter
from apps.catalog.views import CarViewSet
from apps.bookings.views import BookingViewSet
from . import integration

router = DefaultRouter()
router.register('cars', CarViewSet, basename='cars')
router.register('bookings', BookingViewSet, basename='bookings')
urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/session/', integration.session),
    path('api/register/', integration.register),
    path('api/login/', integration.sign_in),
    path('api/logout/', integration.sign_out),
    path('api/cars/<int:pk>/quote/', integration.quote),
    path('api/favorites/', integration.favorites),
    path('api/favorites/<int:pk>/', integration.favorite),
    path('api/bookings/<int:pk>/review/', integration.review),
    path('api/maintenance/', integration.maintenance),
    path('api/health/', integration.health),
    path('api/', include(router.urls)),
    path('api-auth/', include('rest_framework.urls')),
]
