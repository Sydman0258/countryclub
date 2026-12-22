from django.db import IntegrityError, transaction
from django.urls import reverse

from bookings.models import Booking
from common.testing import (
    BaseAPITestCase,
    create_booking,
    create_property,
    create_staff,
    create_user,
    future,
)

from .models import Review

Status = Booking.BookingStatus
LIST_URL = reverse("reviews:review-list")
MINE_URL = reverse("reviews:review-mine")


def detail_url(pk):
    return reverse("reviews:review-detail", args=[pk])


def action_url(pk, name):
    return reverse(f"reviews:review-{name}", args=[pk])


def completed_stay(user, prop):
    return create_booking(user, prop, future(-10), future(-7), status=Status.COMPLETED)


class ReviewBase(BaseAPITestCase):
    def setUp(self):
        super().setUp()
        self.prop = create_property()
        self.guest = create_user(
            "guest@example.com", first_name="Mina", last_name="Gurung"
        )
        self.other = create_user(
            "other@example.com", first_name="Raj", last_name="Thapa"
        )
        self.staff = create_staff()

    def payload(self, **overrides):
        data = {
            "property": self.prop.slug,
            "rating": 5,
            "title": "Wonderful stay",
            "comment": "Quiet, clean and friendly staff.",
        }
        data.update(overrides)
        return data

    def make_review(self, user=None, prop=None, approved=True, **kwargs):
        data = dict(
            user=user or self.guest,
            property=prop or self.prop,
            rating=4,
            title="Nice",
            comment="Good place.",
            is_approved=approved,
        )
        data.update(kwargs)
        return Review.objects.create(**data)


class ReviewModelTests(ReviewBase):
    def test_one_review_per_user_per_property_at_database_level(self):
        self.make_review()
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.make_review()

    def test_review_survives_booking_deletion(self):
        stay = completed_stay(self.guest, self.prop)
        review = self.make_review(booking=stay)
        stay.delete()
        review.refresh_from_db()
        self.assertIsNone(review.booking)


class CreateReviewTests(ReviewBase):
    def test_anonymous_cannot_review(self):
        self.assertEqual(
            self.client.post(LIST_URL, self.payload(), format="json").status_code, 403
        )

    def test_cannot_review_without_a_stay(self):
        self.client.force_authenticate(self.guest)
        response = self.client.post(LIST_URL, self.payload(), format="json")
        self.assertEqual(response.status_code, 403)
        self.assertEqual(Review.objects.count(), 0)

    def test_pending_confirmed_or_cancelled_bookings_do_not_qualify(self):
        self.client.force_authenticate(self.guest)

        for status in (Status.PENDING, Status.CONFIRMED, Status.CANCELLED):
            with self.subTest(status=status):
                Booking.objects.all().delete()
                create_booking(
                    self.guest, self.prop, future(-10), future(-7), status=status
                )
                self.assertEqual(
                    self.client.post(
                        LIST_URL, self.payload(), format="json"
                    ).status_code,
                    403,
                )

    def test_someone_elses_stay_does_not_qualify(self):
        completed_stay(self.other, self.prop)
        self.client.force_authenticate(self.guest)
        self.assertEqual(
            self.client.post(LIST_URL, self.payload(), format="json").status_code, 403
        )

    def test_stay_at_a_different_property_does_not_qualify(self):
        completed_stay(self.guest, create_property(name="Elsewhere"))
        self.client.force_authenticate(self.guest)
        self.assertEqual(
            self.client.post(LIST_URL, self.payload(), format="json").status_code, 403
        )

    def test_completed_stay_allows_review_pending_moderation(self):
        stay = completed_stay(self.guest, self.prop)
        self.client.force_authenticate(self.guest)

        response = self.client.post(LIST_URL, self.payload(), format="json")

        self.assertEqual(response.status_code, 201, response.data)
        review = Review.objects.get()
        self.assertEqual(review.user, self.guest)
        self.assertEqual(review.booking, stay)
        self.assertTrue(review.is_verified)
        self.assertFalse(review.is_approved)
        self.assertEqual(response.data["author"], "Mina G.")

    def test_client_cannot_set_privileged_fields(self):
        completed_stay(self.guest, self.prop)
        self.client.force_authenticate(self.guest)

        response = self.client.post(
            LIST_URL,
            self.payload(
                user=self.other.pk, is_approved=True, is_verified=False, booking=9999
            ),
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        review = Review.objects.get()
        self.assertEqual(review.user, self.guest)
        self.assertFalse(review.is_approved)
        self.assertTrue(review.is_verified)

    def test_duplicate_review_is_a_400_not_a_500(self):
        completed_stay(self.guest, self.prop)
        self.make_review()
        self.client.force_authenticate(self.guest)

        response = self.client.post(LIST_URL, self.payload(), format="json")

        self.assertEqual(response.status_code, 400)
        self.assertIn("property", response.data)
        self.assertEqual(Review.objects.count(), 1)

    def test_validation(self):
        completed_stay(self.guest, self.prop)
        self.client.force_authenticate(self.guest)

        for field, value in (
            ("rating", 0),
            ("rating", 6),
            ("rating", -1),
            ("rating", "five"),
            ("title", "   "),
            ("title", "x" * 201),
            ("comment", ""),
            ("property", "does-not-exist"),
        ):
            with self.subTest(field=field, value=value):
                response = self.client.post(
                    LIST_URL, self.payload(**{field: value}), format="json"
                )
                self.assertEqual(response.status_code, 400)
                self.assertIn(field, response.data)

    def test_missing_fields(self):
        self.client.force_authenticate(self.guest)
        response = self.client.post(LIST_URL, {}, format="json")
        self.assertEqual(response.status_code, 400)
        for field in ("property", "rating", "title", "comment"):
            self.assertIn(field, response.data)

    def test_creation_is_throttled(self):
        self.client.force_authenticate(self.guest)

        for _ in range(10):
            self.client.post(LIST_URL, self.payload(), format="json")

        self.assertEqual(
            self.client.post(LIST_URL, self.payload(), format="json").status_code, 429
        )


class ReviewVisibilityTests(ReviewBase):
    def setUp(self):
        super().setUp()
        self.approved = self.make_review(self.guest, approved=True)
        self.pending = self.make_review(self.other, approved=False, title="Pending one")

    def ids(self, response):
        return [item["id"] for item in response.data["results"]]

    def test_public_sees_only_approved_reviews(self):
        self.assertEqual(self.ids(self.client.get(LIST_URL)), [self.approved.pk])

    def test_pending_review_detail_is_hidden_from_public_and_others(self):
        self.assertEqual(self.client.get(detail_url(self.pending.pk)).status_code, 404)

        self.client.force_authenticate(self.guest)
        self.assertEqual(self.client.get(detail_url(self.pending.pk)).status_code, 404)

    def test_owner_sees_their_pending_review(self):
        self.client.force_authenticate(self.other)

        self.assertEqual(self.client.get(detail_url(self.pending.pk)).status_code, 200)
        self.assertCountEqual(
            self.ids(self.client.get(LIST_URL)), [self.approved.pk, self.pending.pk]
        )

    def test_staff_see_everything(self):
        self.client.force_authenticate(self.staff)
        self.assertCountEqual(
            self.ids(self.client.get(LIST_URL)), [self.approved.pk, self.pending.pk]
        )

    def test_mine_lists_own_reviews_in_all_states(self):
        self.client.force_authenticate(self.other)
        self.assertEqual(self.ids(self.client.get(MINE_URL)), [self.pending.pk])

    def test_mine_requires_authentication(self):
        self.assertEqual(self.client.get(MINE_URL).status_code, 403)

    def test_filter_by_property(self):
        other_prop = create_property(name="Another")
        elsewhere = self.make_review(self.guest, other_prop)

        response = self.client.get(LIST_URL, {"property": other_prop.slug})
        self.assertEqual(self.ids(response), [elsewhere.pk])

        self.assertEqual(
            self.ids(self.client.get(LIST_URL, {"property": "unknown"})), []
        )

    def test_reviewer_email_is_never_exposed(self):
        item = self.client.get(LIST_URL).data["results"][0]
        self.assertNotIn("email", item)
        self.assertNotIn("user", item)
        self.assertNotIn("guest@example.com", str(item))

    def test_author_display_name_variants(self):
        no_name = create_user("anon@example.com")
        review = self.make_review(no_name, create_property(name="X"))
        self.assertEqual(self.client.get(detail_url(review.pk)).data["author"], "Guest")

        first_only = create_user("first@example.com", first_name="Sita")
        review = self.make_review(first_only, create_property(name="Y"))
        self.assertEqual(self.client.get(detail_url(review.pk)).data["author"], "Sita")

    def test_query_count_is_constant(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        with CaptureQueriesContext(connection) as small:
            self.client.get(LIST_URL)

        for index in range(6):
            self.make_review(
                create_user(f"u{index}@example.com"), create_property(name=f"P{index}")
            )

        with CaptureQueriesContext(connection) as large:
            self.client.get(LIST_URL)

        self.assertEqual(len(small), len(large))


class EditAndDeleteReviewTests(ReviewBase):
    def setUp(self):
        super().setUp()
        self.review = self.make_review(self.guest, approved=True)

    def test_owner_edit_resets_approval(self):
        self.client.force_authenticate(self.guest)

        response = self.client.patch(
            detail_url(self.review.pk),
            {"rating": 2, "comment": "Changed my mind."},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.review.refresh_from_db()
        self.assertEqual(self.review.rating, 2)
        self.assertFalse(self.review.is_approved)

    def test_owner_cannot_self_approve_or_change_property_or_author(self):
        elsewhere = create_property(name="Elsewhere")
        Review.objects.filter(pk=self.review.pk).update(is_verified=True)
        self.client.force_authenticate(self.guest)

        self.client.patch(
            detail_url(self.review.pk),
            {"is_approved": True, "is_verified": False},
            format="json",
        )
        self.review.refresh_from_db()
        self.assertFalse(self.review.is_approved)
        self.assertTrue(self.review.is_verified)

        response = self.client.patch(
            detail_url(self.review.pk), {"property": elsewhere.slug}, format="json"
        )
        self.assertEqual(response.status_code, 400)
        self.review.refresh_from_db()
        self.assertEqual(self.review.property, self.prop)

    def test_others_cannot_edit(self):
        self.client.force_authenticate(self.other)
        self.assertEqual(
            self.client.patch(
                detail_url(self.review.pk), {"rating": 1}, format="json"
            ).status_code,
            404,
        )

    def test_staff_cannot_edit_someone_elses_words(self):
        self.client.force_authenticate(self.staff)
        self.assertEqual(
            self.client.patch(
                detail_url(self.review.pk), {"comment": "edited"}, format="json"
            ).status_code,
            404,
        )

    def test_put_is_not_allowed(self):
        self.client.force_authenticate(self.guest)
        self.assertEqual(
            self.client.put(
                detail_url(self.review.pk), self.payload(), format="json"
            ).status_code,
            405,
        )

    def test_owner_can_delete(self):
        self.client.force_authenticate(self.guest)
        self.assertEqual(
            self.client.delete(detail_url(self.review.pk)).status_code, 204
        )
        self.assertFalse(Review.objects.exists())

    def test_others_cannot_delete(self):
        self.client.force_authenticate(self.other)
        self.assertEqual(
            self.client.delete(detail_url(self.review.pk)).status_code, 404
        )
        self.assertTrue(Review.objects.exists())

    def test_anonymous_cannot_delete(self):
        self.assertEqual(
            self.client.delete(detail_url(self.review.pk)).status_code, 403
        )

    def test_staff_can_delete_any_review(self):
        self.client.force_authenticate(self.staff)
        self.assertEqual(
            self.client.delete(detail_url(self.review.pk)).status_code, 204
        )

    def test_deleting_allows_a_new_review(self):
        completed_stay(self.guest, self.prop)
        self.client.force_authenticate(self.guest)
        self.client.delete(detail_url(self.review.pk))

        self.assertEqual(
            self.client.post(LIST_URL, self.payload(), format="json").status_code, 201
        )


class ModerationTests(ReviewBase):
    def setUp(self):
        super().setUp()
        self.review = self.make_review(self.guest, approved=False)

    def test_staff_approve_and_reject(self):
        self.client.force_authenticate(self.staff)

        approved = self.client.post(action_url(self.review.pk, "approve"))
        self.assertEqual(approved.status_code, 200)
        self.assertTrue(approved.data["is_approved"])

        rejected = self.client.post(action_url(self.review.pk, "reject"))
        self.assertEqual(rejected.status_code, 200)
        self.assertFalse(rejected.data["is_approved"])

    def test_non_staff_cannot_moderate(self):
        for user in (None, self.guest, self.other):
            with self.subTest(user=user):
                self.client.force_authenticate(user)
                for name in ("approve", "reject"):
                    self.assertIn(
                        self.client.post(action_url(self.review.pk, name)).status_code,
                        (403,),
                    )

        self.review.refresh_from_db()
        self.assertFalse(self.review.is_approved)

    def test_approved_review_becomes_public_and_counts_in_rating(self):
        self.client.force_authenticate(self.staff)
        self.client.post(action_url(self.review.pk, "approve"))

        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(LIST_URL).data["count"], 1)

        prop = self.client.get(
            reverse("properties:property-detail", args=[self.prop.slug])
        ).data
        self.assertEqual(prop["review_count"], 1)
        self.assertEqual(prop["average_rating"], 4.0)

    def test_full_flow_stay_to_published_review(self):
        """Booking -> completion -> review -> approval -> public."""
        from bookings.models import Booking as B

        self.review.delete()
        booking = create_booking(
            self.other, self.prop, future(-6), future(-3), status=Status.CONFIRMED
        )

        self.client.force_authenticate(self.staff)
        self.assertEqual(
            self.client.post(
                reverse("bookings:booking-complete", args=[booking.pk])
            ).status_code,
            200,
        )
        self.assertEqual(B.objects.get(pk=booking.pk).status, Status.COMPLETED)

        self.client.force_authenticate(self.other)
        created = self.client.post(LIST_URL, self.payload(), format="json")
        self.assertEqual(created.status_code, 201)

        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(LIST_URL).data["count"], 0)

        self.client.force_authenticate(self.staff)
        self.client.post(action_url(created.data["id"], "approve"))

        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(LIST_URL).data["count"], 1)
