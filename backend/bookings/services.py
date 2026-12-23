"""
Booking business rules.

Views and serializers stay thin; everything that must be atomic or that
protects an invariant lives here.

Availability model
------------------
A stay occupies the nights [check_in, check_out). A guest may check in on
the day another guest checks out. PENDING and CONFIRMED bookings block the
dates; CANCELLED and COMPLETED ones do not.

Concurrency
-----------
``create_booking`` runs in a transaction and locks the property row with
``select_for_update()`` before checking for overlaps, so two simultaneous
requests for the same property are serialised (PostgreSQL/MySQL). On SQLite
``select_for_update`` is a no-op, but the database is configured with
``transaction_mode = IMMEDIATE`` so writers are serialised by the database
itself.
"""

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Exists, OuterRef
from django.utils import timezone

from properties.models import Property

from .models import Booking

BLOCKING_STATUSES = (
    Booking.BookingStatus.PENDING,
    Booking.BookingStatus.CONFIRMED,
)


class BookingValidationError(Exception):
    """The request breaks a field-level rule (HTTP 400)."""

    def __init__(self, errors):
        super().__init__(errors)
        self.errors = errors


class BookingConflict(Exception):
    """The dates are no longer available (HTTP 409)."""


class BookingStateError(Exception):
    """The action is not allowed in the booking's current state (HTTP 409)."""


class BookingPermissionError(Exception):
    """The actor may not perform this action (HTTP 403)."""


def nights_between(check_in, check_out):
    return (check_out - check_in).days


def calculate_total(prop, check_in, check_out):
    return prop.price_per_night * nights_between(check_in, check_out)


def validate_stay(prop, check_in, check_out, guests):
    """Return {field: [messages]} for every broken rule (empty when valid)."""
    errors = {}
    today = timezone.localdate()

    if check_in < today:
        errors["check_in"] = ["Check-in cannot be in the past."]

    if check_out <= check_in:
        errors["check_out"] = ["Check-out must be after check-in."]
    elif nights_between(check_in, check_out) > settings.BOOKING_MAX_NIGHTS:
        errors["check_out"] = [
            f"Stays are limited to {settings.BOOKING_MAX_NIGHTS} nights."
        ]

    if guests < 1:
        errors["guests"] = ["At least one guest is required."]
    elif guests > prop.max_guests:
        errors["guests"] = ["Guest count exceeds property capacity."]

    if not prop.is_available:
        errors["property"] = ["This property is not available for booking."]

    return errors


def overlapping_bookings(prop, check_in, check_out):
    return Booking.objects.filter(
        property=prop,
        status__in=BLOCKING_STATUSES,
        check_in__lt=check_out,
        check_out__gt=check_in,
    )


def is_available(prop, check_in, check_out):
    return not overlapping_bookings(prop, check_in, check_out).exists()


def filter_available(queryset, check_in, check_out):
    """Restrict a Property queryset to those free for the whole stay."""
    overlapping = Booking.objects.filter(
        property=OuterRef("pk"),
        status__in=BLOCKING_STATUSES,
        check_in__lt=check_out,
        check_out__gt=check_in,
    )

    return queryset.filter(~Exists(overlapping))


@transaction.atomic
def create_booking(
    *, user, property_id, check_in, check_out, guests, special_requests=""
):
    """
    Create a PENDING booking. All rules are re-checked inside the
    transaction, after the property row is locked; the price is always
    computed here, never taken from the client.
    """
    prop = Property.objects.select_for_update().get(pk=property_id)

    errors = validate_stay(prop, check_in, check_out, guests)

    if errors:
        raise BookingValidationError(errors)

    if not user.is_staff:
        # Lock the guest too, so parallel requests cannot slip past the cap.
        get_user_model().objects.select_for_update().get(pk=user.pk)
        pending = Booking.objects.filter(
            user=user,
            status=Booking.BookingStatus.PENDING,
            check_out__gte=timezone.localdate(),
        ).count()

        if pending >= settings.BOOKING_MAX_PENDING:
            raise BookingConflict("You have too many bookings awaiting confirmation.")

    if not is_available(prop, check_in, check_out):
        raise BookingConflict("The property is not available for the selected dates.")

    return Booking.objects.create(
        user=user,
        property=prop,
        check_in=check_in,
        check_out=check_out,
        guests=guests,
        special_requests=special_requests,
        total_price=calculate_total(prop, check_in, check_out),
        status=Booking.BookingStatus.PENDING,
    )


@transaction.atomic
def change_status(*, booking_id, action, actor):
    """
    Apply a lifecycle transition: confirm | cancel | complete.

    pending   -> confirmed   (staff)
    pending / confirmed -> cancelled (owner before check-in, or staff)
    confirmed -> completed   (staff, on or after check-out)
    """
    Status = Booking.BookingStatus
    booking = Booking.objects.select_for_update().get(pk=booking_id)
    today = timezone.localdate()

    if action == "confirm":
        if not actor.is_staff:
            raise BookingPermissionError("Only staff can confirm bookings.")

        if booking.status != Status.PENDING:
            raise BookingStateError("Only pending bookings can be confirmed.")

        booking.status = Status.CONFIRMED

    elif action == "cancel":
        if booking.user_id != actor.pk and not actor.is_staff:
            raise BookingPermissionError("You cannot cancel this booking.")

        if booking.status not in (Status.PENDING, Status.CONFIRMED):
            raise BookingStateError(
                "Only pending or confirmed bookings can be cancelled."
            )

        if not actor.is_staff and today >= booking.check_in:
            raise BookingStateError(
                "A booking cannot be cancelled once the stay has started."
            )

        booking.status = Status.CANCELLED

    elif action == "complete":
        if not actor.is_staff:
            raise BookingPermissionError("Only staff can complete bookings.")

        if booking.status != Status.CONFIRMED:
            raise BookingStateError("Only confirmed bookings can be completed.")

        if today < booking.check_out:
            raise BookingStateError(
                "A stay can only be completed on or after its check-out date."
            )

        booking.status = Status.COMPLETED

    else:
        raise ValueError(f"Unknown booking action: {action}")

    booking.save(update_fields=["status", "updated_at"])
    return booking
