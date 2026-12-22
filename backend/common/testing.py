"""Shared helpers for the test suites."""

import tempfile
from datetime import timedelta
from decimal import Decimal
from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.utils import timezone
from PIL import Image
from rest_framework.test import APITestCase

User = get_user_model()

DEFAULT_PASSWORD = "S3cure-Passphrase!42"


class BaseAPITestCase(APITestCase):
    """Isolated media directory and a clean throttle cache per test."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.enterClassContext(override_settings(MEDIA_ROOT=tmp.name))

    def setUp(self):
        super().setUp()
        cache.clear()


def make_image_file(name="photo.png", image_format="PNG", size=(20, 20)):
    buffer = BytesIO()
    Image.new("RGB", size, "red").save(buffer, format=image_format)
    return SimpleUploadedFile(name, buffer.getvalue())


def create_user(email="guest@example.com", password=DEFAULT_PASSWORD, **extra):
    return User.objects.create_user(email=email, password=password, **extra)


def create_staff(email="staff@example.com", password=DEFAULT_PASSWORD):
    return User.objects.create_user(email=email, password=password, is_staff=True)


def create_property(**overrides):
    from properties.models import Property

    data = {
        "name": "Lakeview Villa",
        "location": "Pokhara",
        "price_per_night": Decimal("100.00"),
        "about": "A quiet villa by the lake.",
        "max_guests": 4,
    }
    data.update(overrides)
    return Property.objects.create(**data)


def future(days):
    return timezone.localdate() + timedelta(days=days)


def create_booking(user, prop, check_in=None, check_out=None, **overrides):
    from bookings.models import Booking

    check_in = check_in or future(10)
    check_out = check_out or future(13)
    nights = (check_out - check_in).days

    data = {
        "user": user,
        "property": prop,
        "check_in": check_in,
        "check_out": check_out,
        "guests": 2,
        "total_price": prop.price_per_night * nights,
    }
    data.update(overrides)
    return Booking.objects.create(**data)
