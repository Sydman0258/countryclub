from django.urls import path
from rest_framework.routers import SimpleRouter

from .views import AvailabilityView, BookingViewSet

app_name = "bookings"

router = SimpleRouter()
router.register("", BookingViewSet, basename="booking")

urlpatterns = [
    # Must come before the router, whose detail route would swallow it.
    path("availability/", AvailabilityView.as_view(), name="availability"),
] + router.urls
