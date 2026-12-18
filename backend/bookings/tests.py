from decimal import Decimal

from django.db import IntegrityError, transaction
from django.test import override_settings
from django.urls import reverse

from common.testing import (
    BaseAPITestCase,
    create_booking,
    create_property,
    create_staff,
    create_user,
    future,
)
from properties.models import Property

from . import services
from .models import Booking

Status = Booking.BookingStatus
LIST_URL = reverse("bookings:booking-list")
AVAILABILITY_URL = reverse("bookings:availability")


def detail_url(pk):
    return reverse("bookings:booking-detail", args=[pk])


def action_url(pk, name):
    return reverse(f"bookings:booking-{name}", args=[pk])


class BookingModelConstraintTests(BaseAPITestCase):
    """The database must hold the invariants even if the API is bypassed."""

    def setUp(self):
        super().setUp()
        self.user = create_user()
        self.prop = create_property()

    def make(self, **overrides):
        data = dict(
            user=self.user,
            property=self.prop,
            check_in=future(5),
            check_out=future(7),
            guests=2,
            total_price=Decimal("200.00"),
        )
        data.update(overrides)
        return Booking.objects.create(**data)

    def test_check_out_must_be_after_check_in(self):
        for check_out in (future(5), future(4)):
            with self.subTest(check_out=check_out):
                with self.assertRaises(IntegrityError), transaction.atomic():
                    self.make(check_out=check_out)

    def test_negative_price_rejected(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.make(total_price=Decimal("-1"))

    def test_zero_guests_rejected(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.make(guests=0)

    def test_valid_booking_saves_with_pending_default(self):
        self.assertEqual(self.make().status, Status.PENDING)


class CreateBookingTests(BaseAPITestCase):
    def setUp(self):
        super().setUp()
        self.guest = create_user("guest@example.com", first_name="Mina")
        self.prop = create_property(price_per_night=Decimal("120.00"), max_guests=4)
        self.client.force_authenticate(self.guest)

    def payload(self, **overrides):
        data = {
            "property": self.prop.slug,
            "check_in": str(future(10)),
            "check_out": str(future(13)),
            "guests": 2,
            "special_requests": "Late arrival",
        }
        data.update(overrides)
        return data

    def post(self, **overrides):
        return self.client.post(LIST_URL, self.payload(**overrides), format="json")

    def test_create_success_computes_price_server_side(self):
        response = self.post()

        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(Decimal(response.data["total_price"]), Decimal("360.00"))
        self.assertEqual(response.data["nights"], 3)
        self.assertEqual(response.data["status"], "pending")
        self.assertEqual(response.data["property"]["slug"], self.prop.slug)
        self.assertEqual(response.data["guest"]["email"], "guest@example.com")

    def test_client_cannot_set_owner_price_or_status(self):
        other = create_user("victim@example.com")

        response = self.post(user=other.pk, total_price="1.00", status="confirmed")

        self.assertEqual(response.status_code, 201)
        booking = Booking.objects.get()
        self.assertEqual(booking.user, self.guest)
        self.assertEqual(booking.total_price, Decimal("360.00"))
        self.assertEqual(booking.status, Status.PENDING)

    def test_anonymous_rejected(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.post().status_code, 403)

    def test_validation_errors(self):
        cases = {
            "check_in": [
                self.payload(check_in=str(future(-1)), check_out=str(future(2)))
            ],
            "check_out": [
                self.payload(check_out=str(future(10))),
                self.payload(check_out=str(future(5))),
            ],
            "guests": [
                self.payload(guests=0),
                self.payload(guests=5),
                self.payload(guests="x"),
            ],
            "property": [self.payload(property="does-not-exist")],
        }

        for field, payloads in cases.items():
            for payload in payloads:
                with self.subTest(field=field, payload=payload):
                    response = self.client.post(LIST_URL, payload, format="json")
                    self.assertEqual(response.status_code, 400)
                    self.assertIn(field, response.data)

        self.assertEqual(Booking.objects.count(), 0)

    def test_missing_fields(self):
        response = self.client.post(LIST_URL, {}, format="json")
        self.assertEqual(response.status_code, 400)
        for field in ("property", "check_in", "check_out", "guests"):
            self.assertIn(field, response.data)

    def test_malformed_dates(self):
        self.assertEqual(self.post(check_in="tomorrow").status_code, 400)

    @override_settings(BOOKING_MAX_NIGHTS=5)
    def test_maximum_stay_length(self):
        self.assertEqual(self.post(check_out=str(future(16))).status_code, 400)
        self.assertEqual(self.post(check_out=str(future(15))).status_code, 201)

    def test_unavailable_property_cannot_be_booked(self):
        self.prop.is_available = False
        self.prop.save()
        self.assertEqual(self.post().status_code, 400)

    def test_overlapping_booking_is_a_409(self):
        create_booking(
            create_user("first@example.com"), self.prop, future(10), future(13)
        )

        for check_in, check_out in (
            (future(10), future(13)),  # identical
            (future(11), future(12)),  # inside
            (future(8), future(11)),  # overlaps start
            (future(12), future(15)),  # overlaps end
            (future(8), future(15)),  # encloses
        ):
            with self.subTest(check_in=check_in, check_out=check_out):
                response = self.post(check_in=str(check_in), check_out=str(check_out))
                self.assertEqual(response.status_code, 409)

        self.assertEqual(Booking.objects.count(), 1)

    def test_back_to_back_stays_are_allowed(self):
        create_booking(
            create_user("first@example.com"), self.prop, future(10), future(13)
        )

        self.assertEqual(
            self.post(check_in=str(future(13)), check_out=str(future(15))).status_code,
            201,
        )
        self.assertEqual(
            self.post(check_in=str(future(7)), check_out=str(future(10))).status_code,
            201,
        )

    def test_only_pending_and_confirmed_block_dates(self):
        owner = create_user("first@example.com")

        for status, blocks in (
            (Status.PENDING, True),
            (Status.CONFIRMED, True),
            (Status.CANCELLED, False),
            (Status.COMPLETED, False),
        ):
            with self.subTest(status=status):
                Booking.objects.all().delete()
                create_booking(owner, self.prop, future(10), future(13), status=status)
                expected = 409 if blocks else 201
                self.assertEqual(self.post().status_code, expected)

    def test_other_properties_are_unaffected(self):
        other = create_property(name="Other")
        create_booking(create_user("first@example.com"), other, future(10), future(13))
        self.assertEqual(self.post().status_code, 201)

    def test_service_rechecks_availability_authoritatively(self):
        """create_booking is the guard that matters, not the serializer."""
        create_booking(
            create_user("first@example.com"), self.prop, future(10), future(13)
        )

        with self.assertRaises(services.BookingConflict):
            services.create_booking(
                user=self.guest,
                property_id=self.prop.pk,
                check_in=future(11),
                check_out=future(12),
                guests=1,
            )

        with self.assertRaises(services.BookingValidationError) as ctx:
            services.create_booking(
                user=self.guest,
                property_id=self.prop.pk,
                check_in=future(20),
                check_out=future(19),
                guests=99,
            )
        self.assertIn("guests", ctx.exception.errors)

    def test_price_uses_price_at_booking_time(self):
        self.post()
        Property.objects.filter(pk=self.prop.pk).update(
            price_per_night=Decimal("999.00")
        )
        self.assertEqual(Booking.objects.get().total_price, Decimal("360.00"))

    def test_creation_is_throttled(self):
        for index in range(20):
            self.client.post(
                LIST_URL,
                self.payload(
                    check_in=str(future(100 + index * 3)),
                    check_out=str(future(102 + index * 3)),
                ),
                format="json",
            )

        self.assertEqual(self.post().status_code, 429)


class BookingReadTests(BaseAPITestCase):
    def setUp(self):
        super().setUp()
        self.alice = create_user("alice@example.com")
        self.bob = create_user("bob@example.com")
        self.prop = create_property()
        self.alice_booking = create_booking(
            self.alice, self.prop, future(10), future(12)
        )
        self.bob_booking = create_booking(self.bob, self.prop, future(20), future(22))

    def test_anonymous_rejected(self):
        self.assertEqual(self.client.get(LIST_URL).status_code, 403)

    def test_guests_only_see_their_own_bookings(self):
        self.client.force_authenticate(self.alice)

        listing = self.client.get(LIST_URL)
        self.assertEqual(
            [b["id"] for b in listing.data["results"]], [self.alice_booking.pk]
        )

    def test_other_guests_booking_is_a_404(self):
        self.client.force_authenticate(self.alice)

        self.assertEqual(
            self.client.get(detail_url(self.alice_booking.pk)).status_code, 200
        )
        self.assertEqual(
            self.client.get(detail_url(self.bob_booking.pk)).status_code, 404
        )

    def test_staff_see_everything(self):
        self.client.force_authenticate(create_staff())
        self.assertEqual(self.client.get(LIST_URL).data["count"], 2)
        self.assertEqual(
            self.client.get(detail_url(self.bob_booking.pk)).status_code, 200
        )

    def test_status_filter(self):
        self.client.force_authenticate(create_staff())
        Booking.objects.filter(pk=self.bob_booking.pk).update(status=Status.CONFIRMED)

        response = self.client.get(LIST_URL, {"status": "confirmed"})
        self.assertEqual(
            [b["id"] for b in response.data["results"]], [self.bob_booking.pk]
        )

        self.assertEqual(
            self.client.get(LIST_URL, {"status": "bogus"}).status_code, 400
        )

    def test_bookings_cannot_be_edited_or_deleted_through_the_api(self):
        self.client.force_authenticate(self.alice)
        url = detail_url(self.alice_booking.pk)

        for method in (self.client.put, self.client.patch):
            self.assertEqual(method(url, {"guests": 1}, format="json").status_code, 405)
        self.assertEqual(self.client.delete(url).status_code, 405)

    def test_list_query_count_is_constant(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        self.client.force_authenticate(create_staff())

        with CaptureQueriesContext(connection) as small:
            self.client.get(LIST_URL)

        for index in range(6):
            create_booking(self.alice, create_property(name=f"P{index}"))

        with CaptureQueriesContext(connection) as large:
            self.client.get(LIST_URL)

        self.assertEqual(len(small), len(large))


class BookingLifecycleTests(BaseAPITestCase):
    def setUp(self):
        super().setUp()
        self.guest = create_user("guest@example.com")
        self.other = create_user("other@example.com")
        self.staff = create_staff()
        self.prop = create_property()

    def booking(self, **kwargs):
        return create_booking(self.guest, self.prop, **kwargs)

    # --- cancel -----------------------------------------------------------

    def test_guest_can_cancel_own_future_booking(self):
        booking = self.booking()
        self.client.force_authenticate(self.guest)

        response = self.client.post(action_url(booking.pk, "cancel"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "cancelled")

    def test_cancelled_dates_become_available_again(self):
        booking = self.booking()
        self.client.force_authenticate(self.guest)
        self.client.post(action_url(booking.pk, "cancel"))

        self.client.force_authenticate(self.other)
        response = self.client.post(
            LIST_URL,
            {
                "property": self.prop.slug,
                "check_in": str(future(10)),
                "check_out": str(future(13)),
                "guests": 1,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201)

    def test_guest_cannot_cancel_someone_elses_booking(self):
        booking = self.booking()
        self.client.force_authenticate(self.other)

        self.assertEqual(
            self.client.post(action_url(booking.pk, "cancel")).status_code, 404
        )
        booking.refresh_from_db()
        self.assertEqual(booking.status, Status.PENDING)

    def test_cannot_cancel_twice_or_after_completion(self):
        self.client.force_authenticate(self.guest)

        cancelled = self.booking(status=Status.CANCELLED)
        self.assertEqual(
            self.client.post(action_url(cancelled.pk, "cancel")).status_code, 409
        )

        done = self.booking(
            status=Status.COMPLETED, check_in=future(-5), check_out=future(-2)
        )
        self.assertEqual(
            self.client.post(action_url(done.pk, "cancel")).status_code, 409
        )

    def test_guest_cannot_cancel_once_stay_has_started(self):
        started = self.booking(check_in=future(0), check_out=future(2))
        self.client.force_authenticate(self.guest)

        self.assertEqual(
            self.client.post(action_url(started.pk, "cancel")).status_code, 409
        )

    def test_staff_can_cancel_any_booking_even_after_start(self):
        started = self.booking(
            check_in=future(0), check_out=future(2), status=Status.CONFIRMED
        )
        self.client.force_authenticate(self.staff)

        self.assertEqual(
            self.client.post(action_url(started.pk, "cancel")).status_code, 200
        )

    # --- confirm ----------------------------------------------------------

    def test_staff_confirms_pending_booking(self):
        booking = self.booking()
        self.client.force_authenticate(self.staff)

        response = self.client.post(action_url(booking.pk, "confirm"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "confirmed")

    def test_guest_cannot_confirm_even_their_own_booking(self):
        booking = self.booking()
        self.client.force_authenticate(self.guest)

        self.assertEqual(
            self.client.post(action_url(booking.pk, "confirm")).status_code, 403
        )
        booking.refresh_from_db()
        self.assertEqual(booking.status, Status.PENDING)

    def test_anonymous_cannot_use_actions(self):
        booking = self.booking()
        for name in ("cancel", "confirm", "complete"):
            self.assertEqual(
                self.client.post(action_url(booking.pk, name)).status_code, 403
            )

    def test_only_pending_can_be_confirmed(self):
        confirmed = self.booking(status=Status.CONFIRMED)
        self.client.force_authenticate(self.staff)
        self.assertEqual(
            self.client.post(action_url(confirmed.pk, "confirm")).status_code, 409
        )

    # --- complete ---------------------------------------------------------

    def test_staff_completes_confirmed_booking_after_checkout(self):
        past = self.booking(
            check_in=future(-5), check_out=future(-2), status=Status.CONFIRMED
        )
        self.client.force_authenticate(self.staff)

        response = self.client.post(action_url(past.pk, "complete"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "completed")

    def test_cannot_complete_before_checkout_or_when_pending(self):
        self.client.force_authenticate(self.staff)

        ongoing = self.booking(status=Status.CONFIRMED)  # checks out in the future
        self.assertEqual(
            self.client.post(action_url(ongoing.pk, "complete")).status_code, 409
        )

        pending = self.booking(check_in=future(-5), check_out=future(-2))
        self.assertEqual(
            self.client.post(action_url(pending.pk, "complete")).status_code, 409
        )

    def test_guest_cannot_complete(self):
        past = self.booking(
            check_in=future(-5), check_out=future(-2), status=Status.CONFIRMED
        )
        self.client.force_authenticate(self.guest)
        self.assertEqual(
            self.client.post(action_url(past.pk, "complete")).status_code, 403
        )

    def test_unknown_service_action_is_rejected(self):
        booking = self.booking()
        with self.assertRaises(ValueError):
            services.change_status(
                booking_id=booking.pk, action="explode", actor=self.staff
            )


class AvailabilityEndpointTests(BaseAPITestCase):
    def setUp(self):
        super().setUp()
        self.prop = create_property(price_per_night=Decimal("100.00"), max_guests=4)

    def get(self, **overrides):
        params = {
            "property": self.prop.slug,
            "check_in": str(future(10)),
            "check_out": str(future(12)),
        }
        params.update(overrides)
        return self.client.get(AVAILABILITY_URL, params)

    def test_public_quote_for_free_dates(self):
        response = self.get()

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["available"])
        self.assertEqual(response.data["nights"], 2)
        self.assertEqual(Decimal(str(response.data["total_price"])), Decimal("200.00"))

    def test_booked_dates_report_unavailable(self):
        create_booking(create_user(), self.prop, future(11), future(14))
        self.assertFalse(self.get().data["available"])

    def test_route_is_not_shadowed_by_booking_detail(self):
        self.assertEqual(AVAILABILITY_URL, "/api/bookings/availability/")

    def test_invalid_requests(self):
        self.assertEqual(self.get(property="nope").status_code, 400)
        self.assertEqual(self.get(check_out=str(future(9))).status_code, 400)
        self.assertEqual(self.get(guests=99).status_code, 400)
        self.assertEqual(self.client.get(AVAILABILITY_URL).status_code, 400)

    def test_is_throttled(self):
        for _ in range(60):
            self.get()
        self.assertEqual(self.get().status_code, 429)
