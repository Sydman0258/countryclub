from rest_framework import mixins, permissions, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from common.exceptions import Conflict

from .. import services
from ..models import Booking
from .serializers import (
    AvailabilityQuerySerializer,
    BookingCreateSerializer,
    BookingSerializer,
)


class BookingViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    """
    Guests create and view their own bookings and may cancel them.
    Staff can see every booking and confirm / complete / cancel them.

    Bookings are never edited in place: to change dates, cancel and rebook.
    """

    throttle_classes = [ScopedRateThrottle]

    def get_throttles(self):
        # ScopedRateThrottle is a no-op while throttle_scope is None.
        self.throttle_scope = "booking-create" if self.action == "create" else None
        return super().get_throttles()

    def get_permissions(self):
        if self.action in ("confirm", "complete"):
            return [permissions.IsAdminUser()]

        return [permissions.IsAuthenticated()]

    def get_serializer_class(self):
        if self.action == "create":
            return BookingCreateSerializer

        return BookingSerializer

    def get_queryset(self):
        user = self.request.user
        queryset = Booking.objects.select_related("property", "user")

        # Scope by ownership in the query itself, so another guest's
        # booking is a 404 rather than a 403 that confirms it exists.
        if not user.is_staff:
            queryset = queryset.filter(user=user)

        if self.action == "list":
            status_filter = self.request.query_params.get("status")

            if status_filter:
                if status_filter not in Booking.BookingStatus.values:
                    raise serializers.ValidationError({"status": ["Invalid status."]})

                queryset = queryset.filter(status=status_filter)

        return queryset

    def _transition(self, request, action_name):
        booking = self.get_object()

        try:
            updated = services.change_status(
                booking_id=booking.pk, action=action_name, actor=request.user
            )
        except services.BookingPermissionError as exc:
            raise PermissionDenied(str(exc)) from exc
        except services.BookingStateError as exc:
            raise Conflict(str(exc)) from exc

        updated = self.get_queryset().get(pk=updated.pk)
        return Response(BookingSerializer(updated, context={"request": request}).data)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        return self._transition(request, "cancel")

    @action(detail=True, methods=["post"])
    def confirm(self, request, pk=None):
        return self._transition(request, "confirm")

    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        return self._transition(request, "complete")


class AvailabilityView(APIView):
    """
    Public availability and price quote for one property and date range.

    This is advisory: the authoritative check happens again, under a lock,
    when the booking is created.
    """

    permission_classes = [permissions.AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "availability"

    def get(self, request):
        query = AvailabilityQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        data = query.validated_data

        prop = data["property"]
        available = services.is_available(prop, data["check_in"], data["check_out"])

        return Response(
            {
                "property": prop.slug,
                "check_in": data["check_in"],
                "check_out": data["check_out"],
                "nights": services.nights_between(data["check_in"], data["check_out"]),
                "available": available,
                "price_per_night": prop.price_per_night,
                "total_price": services.calculate_total(
                    prop, data["check_in"], data["check_out"]
                ),
            }
        )
