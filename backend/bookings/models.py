from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Q

from common.models import TimeStampedModel


class Booking(TimeStampedModel):
    class BookingStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        CONFIRMED = "confirmed", "Confirmed"
        CANCELLED = "cancelled", "Cancelled"
        COMPLETED = "completed", "Completed"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="bookings"
    )

    property = models.ForeignKey(
        "properties.Property", on_delete=models.PROTECT, related_name="bookings"
    )

    check_in = models.DateField()
    check_out = models.DateField()

    guests = models.PositiveIntegerField(validators=[MinValueValidator(1)])

    total_price = models.DecimalField(max_digits=12, decimal_places=2)

    status = models.CharField(
        max_length=20, choices=BookingStatus.choices, default=BookingStatus.PENDING
    )

    special_requests = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(check_out__gt=F("check_in")),
                name="booking_check_out_after_check_in",
            ),
            models.CheckConstraint(
                condition=Q(total_price__gte=0),
                name="booking_total_price_non_negative",
            ),
            models.CheckConstraint(
                condition=Q(guests__gte=1),
                name="booking_guests_at_least_one",
            ),
        ]
        indexes = [
            # Serves the availability/overlap lookup, the hot query path.
            models.Index(
                fields=["property", "check_in", "check_out"],
                name="booking_property_dates_idx",
            ),
        ]

    def clean(self):
        from django.core.exceptions import ValidationError

        super().clean()

        if self.check_in and self.check_out:
            if self.check_out <= self.check_in:
                raise ValidationError(
                    {"check_out": "Check-out must be after check-in."}
                )

        if self.guests and self.property_id:
            if self.guests > self.property.max_guests:
                raise ValidationError(
                    {"guests": "Guest count exceeds property capacity."}
                )

    def __str__(self):
        return f"{self.user.email} - {self.property.name}"
