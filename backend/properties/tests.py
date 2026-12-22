from decimal import Decimal

from django.db import IntegrityError, connection, transaction
from django.test import override_settings
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from bookings.models import Booking
from common.testing import (
    BaseAPITestCase,
    create_booking,
    create_property,
    create_staff,
    create_user,
    future,
    make_image_file,
)
from reviews.models import Review

from .models import Amenity, Property, PropertyImage

LIST_URL = reverse("properties:property-list")


def detail_url(slug):
    return reverse("properties:property-detail", args=[slug])


def images_url(slug):
    return reverse("properties:property-image-list", args=[slug])


class PropertyModelTests(BaseAPITestCase):
    def test_slug_is_generated_and_unique(self):
        first = create_property(name="Mountain Cabin")
        second = create_property(name="Mountain Cabin")

        self.assertEqual(first.slug, "mountain-cabin")
        self.assertEqual(second.slug, "mountain-cabin-1")

    def test_reserved_slug_is_avoided(self):
        self.assertNotEqual(create_property(name="Amenities").slug, "amenities")

    def test_database_rejects_non_positive_price(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            create_property(price_per_night=Decimal("0.00"))

    def test_database_rejects_zero_guests(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            create_property(max_guests=0)

    def test_only_one_primary_image_per_property(self):
        prop = create_property()
        PropertyImage.objects.create(property=prop, image="a.png", is_primary=True)

        with self.assertRaises(IntegrityError), transaction.atomic():
            PropertyImage.objects.create(property=prop, image="b.png", is_primary=True)

    def test_mutable_defaults_are_not_shared(self):
        first, second = create_property(name="A"), create_property(name="B")
        first.features.append("sauna")
        self.assertEqual(second.features, [])


class PropertyReadTests(BaseAPITestCase):
    def setUp(self):
        super().setUp()
        self.villa = create_property(
            name="Lakeview Villa",
            location="Pokhara",
            property_type="villa",
            price_per_night=Decimal("200.00"),
            max_guests=6,
            is_featured=True,
        )
        self.cabin = create_property(
            name="Pine Cabin",
            location="Nagarkot",
            property_type="cabin",
            price_per_night=Decimal("80.00"),
            max_guests=2,
        )
        self.hidden = create_property(name="Hidden Suite", is_available=False)

    def slugs(self, response):
        return [item["slug"] for item in response.data["results"]]

    def test_anonymous_can_list_but_only_available_properties(self):
        response = self.client.get(LIST_URL)

        self.assertEqual(response.status_code, 200)
        self.assertCountEqual(self.slugs(response), [self.villa.slug, self.cabin.slug])

    def test_staff_sees_unavailable_properties(self):
        self.client.force_authenticate(create_staff())
        self.assertIn(self.hidden.slug, self.slugs(self.client.get(LIST_URL)))

    def test_list_is_paginated(self):
        response = self.client.get(LIST_URL)
        for key in ("count", "next", "previous", "results"):
            self.assertIn(key, response.data)

    def test_list_does_not_expose_private_detail_fields(self):
        item = self.client.get(LIST_URL).data["results"][0]
        self.assertNotIn("about", item)

    def test_filter_by_type(self):
        response = self.client.get(LIST_URL, {"property_type": "cabin"})
        self.assertEqual(self.slugs(response), [self.cabin.slug])

    def test_filter_by_price_range(self):
        response = self.client.get(LIST_URL, {"min_price": "100", "max_price": "250"})
        self.assertEqual(self.slugs(response), [self.villa.slug])

    def test_filter_by_guests(self):
        response = self.client.get(LIST_URL, {"guests": 4})
        self.assertEqual(self.slugs(response), [self.villa.slug])

    def test_filter_featured_true_and_false(self):
        self.assertEqual(
            self.slugs(self.client.get(LIST_URL, {"featured": "true"})),
            [self.villa.slug],
        )
        self.assertEqual(
            self.slugs(self.client.get(LIST_URL, {"featured": "false"})),
            [self.cabin.slug],
        )

    def test_no_featured_param_means_no_filter(self):
        self.assertEqual(self.client.get(LIST_URL).data["count"], 2)

    def test_search_matches_name_or_location(self):
        self.assertEqual(
            self.slugs(self.client.get(LIST_URL, {"search": "nagarkot"})),
            [self.cabin.slug],
        )
        self.assertEqual(
            self.slugs(self.client.get(LIST_URL, {"search": "villa"})),
            [self.villa.slug],
        )

    def test_ordering(self):
        response = self.client.get(LIST_URL, {"ordering": "price_per_night"})
        self.assertEqual(self.slugs(response), [self.cabin.slug, self.villa.slug])

        response = self.client.get(LIST_URL, {"ordering": "-price_per_night"})
        self.assertEqual(self.slugs(response), [self.villa.slug, self.cabin.slug])

    def test_invalid_query_params_return_400(self):
        for params in (
            {"min_price": "abc"},
            {"guests": "0"},
            {"ordering": "password"},
            {"property_type": "castle"},
            {"featured": "maybe"},
            {"min_price": "500", "max_price": "10"},
            {"check_in": str(future(5))},
            {"check_in": str(future(9)), "check_out": str(future(5))},
        ):
            with self.subTest(params=params):
                self.assertEqual(self.client.get(LIST_URL, params).status_code, 400)

    def test_availability_filter_excludes_booked_properties(self):
        guest = create_user()
        create_booking(guest, self.villa, future(10), future(13))

        overlapping = self.client.get(
            LIST_URL, {"check_in": str(future(12)), "check_out": str(future(15))}
        )
        self.assertEqual(self.slugs(overlapping), [self.cabin.slug])

        # Back-to-back (check-in on the other guest's check-out day) is free.
        adjacent = self.client.get(
            LIST_URL, {"check_in": str(future(13)), "check_out": str(future(15))}
        )
        self.assertCountEqual(self.slugs(adjacent), [self.villa.slug, self.cabin.slug])

    def test_cancelled_bookings_do_not_block_availability(self):
        create_booking(
            create_user(),
            self.villa,
            future(10),
            future(13),
            status=Booking.BookingStatus.CANCELLED,
        )

        response = self.client.get(
            LIST_URL, {"check_in": str(future(10)), "check_out": str(future(13))}
        )
        self.assertIn(self.villa.slug, self.slugs(response))

    def test_detail_by_slug_includes_amenities_and_gallery(self):
        wifi = Amenity.objects.create(name="Wi-Fi")
        self.villa.amenities.add(wifi)
        PropertyImage.objects.create(
            property=self.villa, image="x.png", caption="Pool", is_primary=True
        )

        response = self.client.get(detail_url(self.villa.slug))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["amenities"][0]["name"], "Wi-Fi")
        self.assertEqual(response.data["gallery"][0]["caption"], "Pool")
        self.assertIn("about", response.data)

    def test_unavailable_property_detail_is_404_for_public_200_for_staff(self):
        self.assertEqual(self.client.get(detail_url(self.hidden.slug)).status_code, 404)

        self.client.force_authenticate(create_staff())
        self.assertEqual(self.client.get(detail_url(self.hidden.slug)).status_code, 200)

    def test_rating_stats_count_only_approved_reviews(self):
        for index, (rating, approved) in enumerate([(5, True), (4, True), (1, False)]):
            guest = create_user(f"g{index}@example.com")
            Review.objects.create(
                user=guest,
                property=self.villa,
                rating=rating,
                title="t",
                comment="c",
                is_approved=approved,
            )

        data = self.client.get(detail_url(self.villa.slug)).data

        self.assertEqual(data["average_rating"], 4.5)
        self.assertEqual(data["review_count"], 2)

        no_reviews = self.client.get(detail_url(self.cabin.slug)).data
        self.assertIsNone(no_reviews["average_rating"])
        self.assertEqual(no_reviews["review_count"], 0)

    def test_list_query_count_does_not_grow_with_rows(self):
        with CaptureQueriesContext(connection) as small:
            self.client.get(LIST_URL)

        for index in range(8):
            prop = create_property(name=f"Extra {index}")
            Review.objects.create(
                user=create_user(f"e{index}@example.com"),
                property=prop,
                rating=5,
                title="t",
                comment="c",
                is_approved=True,
            )

        with CaptureQueriesContext(connection) as large:
            self.client.get(LIST_URL)

        self.assertEqual(len(small), len(large))

    def test_detail_query_count_does_not_grow_with_amenities(self):
        with CaptureQueriesContext(connection) as small:
            self.client.get(detail_url(self.villa.slug))

        for index in range(6):
            self.villa.amenities.add(Amenity.objects.create(name=f"A{index}"))
            PropertyImage.objects.create(property=self.villa, image=f"{index}.png")

        with CaptureQueriesContext(connection) as large:
            self.client.get(detail_url(self.villa.slug))

        self.assertEqual(len(small), len(large))


class PropertyWriteTests(BaseAPITestCase):
    def setUp(self):
        super().setUp()
        self.payload = {
            "name": "  Forest Retreat ",
            "property_type": "cottage",
            "location": "Bandipur",
            "bedrooms": 3,
            "bathrooms": 2,
            "max_guests": 5,
            "price_per_night": "150.00",
            "about": "Peaceful.",
            "features": ["Fireplace", "Garden"],
            "key_facts": ["Built in 2019"],
        }

    def test_anonymous_cannot_write(self):
        self.assertEqual(
            self.client.post(LIST_URL, self.payload, format="json").status_code, 403
        )

    def test_regular_guest_cannot_write(self):
        self.client.force_authenticate(create_user())
        self.assertEqual(
            self.client.post(LIST_URL, self.payload, format="json").status_code, 403
        )

        prop = create_property()
        self.assertEqual(
            self.client.patch(
                detail_url(prop.slug), {"name": "x"}, format="json"
            ).status_code,
            403,
        )
        self.assertEqual(self.client.delete(detail_url(prop.slug)).status_code, 403)

    def test_staff_can_create_and_slug_is_generated(self):
        self.client.force_authenticate(create_staff())
        amenity = Amenity.objects.create(name="Sauna")

        response = self.client.post(
            LIST_URL,
            {**self.payload, "amenities": [amenity.pk], "slug": "evil-slug"},
            format="json",
        )

        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["slug"], "forest-retreat")
        self.assertEqual(response.data["name"], "Forest Retreat")
        self.assertEqual(response.data["amenities"][0]["name"], "Sauna")
        self.assertIn("average_rating", response.data)

    def test_slug_stays_stable_on_rename(self):
        self.client.force_authenticate(create_staff())
        prop = create_property(name="Old Name")

        response = self.client.patch(
            detail_url(prop.slug), {"name": "New Name"}, format="json"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["slug"], "old-name")
        self.assertEqual(response.data["name"], "New Name")

    def test_validation(self):
        self.client.force_authenticate(create_staff())

        for field, value in (
            ("price_per_night", "0"),
            ("price_per_night", "-5"),
            ("price_per_night", "99999999"),
            ("max_guests", 0),
            ("bedrooms", 500),
            ("name", "   "),
            ("property_type", "castle"),
            ("features", "not-a-list"),
            ("amenities", [9999]),
        ):
            with self.subTest(field=field, value=value):
                response = self.client.post(
                    LIST_URL, {**self.payload, field: value}, format="json"
                )
                self.assertEqual(response.status_code, 400)
                self.assertIn(field, response.data)

        self.assertEqual(Property.objects.count(), 0)

    def test_cover_image_upload_and_validation(self):
        self.client.force_authenticate(create_staff())

        good = self.client.post(
            LIST_URL,
            {
                **self.payload,
                "features": [],
                "key_facts": [],
                "cover_image": make_image_file(),
            },
            format="multipart",
        )
        self.assertEqual(good.status_code, 201, good.data)
        self.assertIn("/media/properties/covers/", good.data["cover_image"])

        bad = self.client.post(
            LIST_URL,
            {
                **self.payload,
                "name": "Other",
                "features": [],
                "key_facts": [],
                "cover_image": make_image_file("a.png", image_format="GIF"),
            },
            format="multipart",
        )
        self.assertEqual(bad.status_code, 400)

    def test_staff_can_delete_unbooked_property(self):
        self.client.force_authenticate(create_staff())
        prop = create_property()
        self.assertEqual(self.client.delete(detail_url(prop.slug)).status_code, 204)

    def test_deleting_a_booked_property_is_a_409_not_a_500(self):
        self.client.force_authenticate(create_staff())
        prop = create_property()
        create_booking(create_user(), prop)

        response = self.client.delete(detail_url(prop.slug))

        self.assertEqual(response.status_code, 409)
        self.assertTrue(Property.objects.filter(pk=prop.pk).exists())


class AmenityTests(BaseAPITestCase):
    url = reverse("properties:amenity-list")

    def test_public_read_staff_write(self):
        Amenity.objects.create(name="Pool")

        self.assertEqual(self.client.get(self.url).status_code, 200)
        self.assertEqual(
            self.client.post(self.url, {"name": "Spa"}, format="json").status_code, 403
        )

        self.client.force_authenticate(create_user())
        self.assertEqual(
            self.client.post(self.url, {"name": "Spa"}, format="json").status_code, 403
        )

        self.client.force_authenticate(create_staff())
        self.assertEqual(
            self.client.post(self.url, {"name": "Spa"}, format="json").status_code, 201
        )

    def test_amenity_names_are_unique(self):
        Amenity.objects.create(name="Pool")
        self.client.force_authenticate(create_staff())
        self.assertEqual(
            self.client.post(self.url, {"name": "Pool"}, format="json").status_code, 400
        )

    def test_amenities_route_is_not_shadowed_by_slug_route(self):
        self.assertEqual(
            reverse("properties:amenity-list"), "/api/properties/amenities/"
        )
        self.assertEqual(self.client.get("/api/properties/amenities/").status_code, 200)


class PropertyImageTests(BaseAPITestCase):
    def setUp(self):
        super().setUp()
        self.prop = create_property()
        self.url = images_url(self.prop.slug)

    def upload(self, **extra):
        return self.client.post(
            self.url,
            {"image": make_image_file(), "caption": "Lobby", **extra},
            format="multipart",
        )

    def test_staff_only_upload(self):
        self.assertEqual(self.upload().status_code, 403)

        self.client.force_authenticate(create_user())
        self.assertEqual(self.upload().status_code, 403)

        self.client.force_authenticate(create_staff())
        response = self.upload()
        self.assertEqual(response.status_code, 201, response.data)
        self.assertIn("/media/properties/gallery/", response.data["image"])

    def test_public_can_list_images(self):
        PropertyImage.objects.create(property=self.prop, image="a.png")
        self.assertEqual(len(self.client.get(self.url).data["results"]), 1)

    def test_invalid_image_rejected(self):
        self.client.force_authenticate(create_staff())
        gif = make_image_file("x.png", image_format="GIF")
        response = self.client.post(self.url, {"image": gif}, format="multipart")
        self.assertEqual(response.status_code, 400)

    def test_setting_a_new_primary_unsets_the_old_one(self):
        self.client.force_authenticate(create_staff())

        first = self.upload(is_primary="true").data["id"]
        second = self.upload(is_primary="true").data["id"]

        self.assertFalse(PropertyImage.objects.get(pk=first).is_primary)
        self.assertTrue(PropertyImage.objects.get(pk=second).is_primary)

        patched = self.client.patch(
            reverse("properties:property-image-detail", args=[self.prop.slug, first]),
            {"is_primary": True},
            format="json",
        )
        self.assertEqual(patched.status_code, 200)
        self.assertEqual(
            PropertyImage.objects.filter(property=self.prop, is_primary=True).count(), 1
        )

    @override_settings(MAX_GALLERY_IMAGES=2)
    def test_gallery_size_limit(self):
        self.client.force_authenticate(create_staff())
        self.upload(), self.upload()
        self.assertEqual(self.upload().status_code, 400)

    def test_images_of_hidden_property_are_404_for_public(self):
        hidden = create_property(name="Secret", is_available=False)
        self.assertEqual(self.client.get(images_url(hidden.slug)).status_code, 404)

    def test_cannot_touch_an_image_through_another_property(self):
        other = create_property(name="Other")
        image = PropertyImage.objects.create(property=other, image="o.png")
        self.client.force_authenticate(create_staff())

        url = reverse(
            "properties:property-image-detail", args=[self.prop.slug, image.pk]
        )
        self.assertEqual(self.client.delete(url).status_code, 404)
        self.assertTrue(PropertyImage.objects.filter(pk=image.pk).exists())


class SeedPropertiesCommandTests(BaseAPITestCase):
    def test_seed_is_idempotent_and_does_not_overwrite_edits(self):
        from django.core.management import call_command

        call_command("seed_properties", "--no-images", verbosity=0)
        self.assertEqual(Property.objects.count(), 6)

        Property.objects.filter(name="Fernhollow").update(
            price_per_night=Decimal("555")
        )
        call_command("seed_properties", "--no-images", verbosity=0)

        self.assertEqual(Property.objects.count(), 6)
        self.assertEqual(
            Property.objects.get(name="Fernhollow").price_per_night, Decimal("555.00")
        )

    def test_seeded_properties_are_listed_by_the_public_api(self):
        from django.core.management import call_command

        call_command("seed_properties", "--no-images", verbosity=0)
        response = self.client.get(LIST_URL)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 6)
