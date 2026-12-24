from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import override_settings
from django.urls import reverse
from django_otp import DEVICE_ID_SESSION_KEY
from django_otp.plugins.otp_static.models import StaticDevice
from rest_framework.test import APIClient

from common.testing import (
    DEFAULT_PASSWORD,
    BaseAPITestCase,
    create_staff,
    create_user,
    make_image_file,
)

User = get_user_model()


def registration_payload(**overrides):
    data = {
        "email": "new.guest@example.com",
        "first_name": "Nima",
        "last_name": "Sherpa",
        "phone_number": "+977 9800000000",
        "password": DEFAULT_PASSWORD,
        "confirm_password": DEFAULT_PASSWORD,
    }
    data.update(overrides)
    return data


class UserModelTests(BaseAPITestCase):
    def test_manager_lowercases_email(self):
        user = User.objects.create_user(
            email="  Mixed.Case@Example.COM ", password=DEFAULT_PASSWORD
        )
        self.assertEqual(user.email, "mixed.case@example.com")

    def test_manager_requires_email(self):
        with self.assertRaises(ValueError):
            User.objects.create_user(email="", password=DEFAULT_PASSWORD)

    def test_database_rejects_case_variant_duplicates(self):
        create_user("dup@example.com")
        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.create(email="DUP@example.com")

    def test_superuser_flags(self):
        admin = User.objects.create_superuser(
            email="root@example.com", password=DEFAULT_PASSWORD
        )
        self.assertTrue(admin.is_staff and admin.is_superuser)


class RegisterTests(BaseAPITestCase):
    url = reverse("accounts:register")

    def test_register_success_hashes_password_and_hides_secrets(self):
        response = self.client.post(self.url, registration_payload())

        self.assertEqual(response.status_code, 201)
        self.assertNotIn("password", response.data)
        self.assertNotIn("confirm_password", response.data)

        user = User.objects.get(email="new.guest@example.com")
        self.assertNotEqual(user.password, DEFAULT_PASSWORD)
        self.assertTrue(user.check_password(DEFAULT_PASSWORD))

    def test_privileged_flags_cannot_be_mass_assigned(self):
        payload = registration_payload(
            is_staff=True, is_superuser=True, is_active=False
        )
        self.client.post(self.url, payload)

        user = User.objects.get(email="new.guest@example.com")
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertTrue(user.is_active)

    def test_email_is_normalised_to_lowercase(self):
        self.client.post(
            self.url, registration_payload(email="Guest.Mixed@Example.COM")
        )
        self.assertTrue(User.objects.filter(email="guest.mixed@example.com").exists())

    def test_case_variant_duplicate_email_is_a_400_not_a_500(self):
        create_user("taken@example.com")

        response = self.client.post(
            self.url, registration_payload(email="TAKEN@example.com")
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("email", response.data)
        self.assertEqual(
            User.objects.filter(email__iexact="taken@example.com").count(), 1
        )

    def test_exact_duplicate_email_rejected(self):
        create_user("taken@example.com")
        response = self.client.post(
            self.url, registration_payload(email="taken@example.com")
        )
        self.assertEqual(response.status_code, 400)

    def test_password_mismatch(self):
        response = self.client.post(
            self.url, registration_payload(confirm_password="different")
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("confirm_password", response.data)

    def test_weak_password_rejected(self):
        response = self.client.post(
            self.url,
            registration_payload(password="12345678", confirm_password="12345678"),
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("password", response.data)

    def test_password_similar_to_email_is_rejected(self):
        """The similarity validator needs the user; it was a no-op before."""
        response = self.client.post(
            self.url,
            registration_payload(
                email="sherpa.nima@example.com",
                password="sherpa.nima",
                confirm_password="sherpa.nima",
            ),
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("password", response.data)

    def test_invalid_phone_rejected(self):
        response = self.client.post(self.url, registration_payload(phone_number="abc"))
        self.assertEqual(response.status_code, 400)
        self.assertIn("phone_number", response.data)

    def test_missing_fields(self):
        response = self.client.post(self.url, {})
        self.assertEqual(response.status_code, 400)
        for field in ("email", "password", "confirm_password"):
            self.assertIn(field, response.data)

    def test_registration_is_throttled(self):
        for i in range(10):
            self.client.post(
                self.url, registration_payload(email=f"user{i}@example.com")
            )

        response = self.client.post(
            self.url, registration_payload(email="one.too.many@example.com")
        )
        self.assertEqual(response.status_code, 429)


class CsrfAndLoginTests(BaseAPITestCase):
    login_url = reverse("accounts:login")

    def setUp(self):
        super().setUp()
        self.user = create_user("guest@example.com")
        self.client = APIClient(enforce_csrf_checks=True)

    def _csrf_token(self):
        response = self.client.get(reverse("accounts:csrf"))
        self.assertEqual(response.status_code, 200)
        return response.data["csrfToken"]

    def test_csrf_endpoint_returns_token_and_sets_cookie(self):
        token = self._csrf_token()
        self.assertTrue(token)
        self.assertIn("csrftoken", self.client.cookies)

    def test_login_requires_csrf_token(self):
        response = self.client.post(
            self.login_url, {"email": "guest@example.com", "password": DEFAULT_PASSWORD}
        )
        self.assertEqual(response.status_code, 403)

    def test_login_success_with_csrf_token(self):
        token = self._csrf_token()

        response = self.client.post(
            self.login_url,
            {"email": "Guest@Example.com", "password": DEFAULT_PASSWORD},
            HTTP_X_CSRFTOKEN=token,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["email"], "guest@example.com")
        self.assertIn("sessionid", self.client.cookies)

        profile = self.client.get(reverse("accounts:profile"))
        self.assertEqual(profile.status_code, 200)

    def test_wrong_password_and_unknown_email_look_identical(self):
        token = self._csrf_token()

        wrong = self.client.post(
            self.login_url,
            {"email": "guest@example.com", "password": "nope"},
            HTTP_X_CSRFTOKEN=token,
        )
        unknown = self.client.post(
            self.login_url,
            {"email": "nobody@example.com", "password": "nope"},
            HTTP_X_CSRFTOKEN=token,
        )

        self.assertEqual(wrong.status_code, 400)
        self.assertEqual(wrong.data, unknown.data)

    def test_inactive_user_cannot_log_in(self):
        self.user.is_active = False
        self.user.save()
        token = self._csrf_token()

        response = self.client.post(
            self.login_url,
            {"email": "guest@example.com", "password": DEFAULT_PASSWORD},
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(response.status_code, 400)

    def test_login_is_throttled(self):
        token = self._csrf_token()

        for _ in range(10):
            self.client.post(
                self.login_url,
                {"email": "guest@example.com", "password": "bad"},
                HTTP_X_CSRFTOKEN=token,
            )

        response = self.client.post(
            self.login_url,
            {"email": "guest@example.com", "password": DEFAULT_PASSWORD},
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(response.status_code, 429)

    def test_logout_ends_session(self):
        self.client.force_login(self.user)
        token = self._csrf_token()

        response = self.client.post(reverse("accounts:logout"), HTTP_X_CSRFTOKEN=token)
        self.assertEqual(response.status_code, 204)

        self.assertEqual(self.client.get(reverse("accounts:profile")).status_code, 403)

    def test_logout_requires_authentication(self):
        self.assertEqual(self.client.post(reverse("accounts:logout")).status_code, 403)

    def test_authenticated_unsafe_request_requires_csrf(self):
        self.client.force_login(self.user)

        response = self.client.patch(reverse("accounts:profile"), {"first_name": "X"})
        self.assertEqual(response.status_code, 403)


class ProfileTests(BaseAPITestCase):
    url = reverse("accounts:profile")

    def setUp(self):
        super().setUp()
        self.user = create_user("guest@example.com", first_name="Mina")
        self.client.force_authenticate(self.user)

    def test_profile_endpoint_works(self):
        """Regression: the serializer used to reference a missing model field."""
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["email"], "guest@example.com")
        self.assertIn("profile_image", response.data)
        self.assertIsNone(response.data["profile_image"])

    def test_anonymous_is_rejected(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_update_allowed_fields(self):
        response = self.client.patch(
            self.url,
            {
                "first_name": "Mira",
                "phone_number": "+977 9811111111",
                "date_of_birth": "1995-04-02",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, "Mira")
        self.assertEqual(str(self.user.date_of_birth), "1995-04-02")

    def test_email_and_privileged_fields_are_read_only(self):
        self.client.patch(
            self.url,
            {
                "email": "hijack@example.com",
                "is_staff": True,
                "is_superuser": True,
                "id": 999,
            },
            format="json",
        )

        self.user.refresh_from_db()
        self.assertEqual(self.user.email, "guest@example.com")
        self.assertFalse(self.user.is_staff or self.user.is_superuser)
        self.assertNotEqual(self.user.pk, 999)

    def test_put_is_not_allowed(self):
        self.assertEqual(self.client.put(self.url, {}, format="json").status_code, 405)

    def test_future_date_of_birth_rejected(self):
        response = self.client.patch(
            self.url, {"date_of_birth": "2999-01-01"}, format="json"
        )
        self.assertEqual(response.status_code, 400)

    def test_upload_profile_image(self):
        response = self.client.patch(
            self.url, {"profile_image": make_image_file("me.png")}, format="multipart"
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("/media/accounts/profiles/", response.data["profile_image"])
        # The client-supplied filename is discarded.
        self.assertNotIn("me.png", response.data["profile_image"])

    def test_non_image_upload_rejected(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        fake = SimpleUploadedFile(
            "evil.png", b"<script>alert(1)</script>", content_type="image/png"
        )
        response = self.client.patch(
            self.url, {"profile_image": fake}, format="multipart"
        )
        self.assertEqual(response.status_code, 400)

    def test_disallowed_format_rejected_even_with_png_extension(self):
        gif = make_image_file("sneaky.png", image_format="GIF")
        response = self.client.patch(
            self.url, {"profile_image": gif}, format="multipart"
        )
        self.assertEqual(response.status_code, 400)

    @override_settings(MAX_IMAGE_UPLOAD_SIZE=10)
    def test_oversized_image_rejected(self):
        response = self.client.patch(
            self.url, {"profile_image": make_image_file()}, format="multipart"
        )
        self.assertEqual(response.status_code, 400)


class ChangePasswordTests(BaseAPITestCase):
    url = reverse("accounts:change-password")
    NEW_PASSWORD = "An0ther-Strong-Pass!77"

    def setUp(self):
        super().setUp()
        self.user = create_user("guest@example.com")

    def _payload(self, **overrides):
        data = {
            "old_password": DEFAULT_PASSWORD,
            "new_password": self.NEW_PASSWORD,
            "confirm_password": self.NEW_PASSWORD,
        }
        data.update(overrides)
        return data

    def test_requires_authentication(self):
        self.assertEqual(self.client.post(self.url, self._payload()).status_code, 403)

    def test_change_password_keeps_the_session_alive(self):
        """Regression: the user used to be logged out after changing password."""
        self.client.force_login(self.user)

        response = self.client.post(self.url, self._payload())
        self.assertEqual(response.status_code, 200)

        # Same session cookie still authenticates.
        self.assertEqual(self.client.get(reverse("accounts:profile")).status_code, 200)

        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(self.NEW_PASSWORD))
        self.assertFalse(self.user.check_password(DEFAULT_PASSWORD))

    def test_other_sessions_are_invalidated(self):
        other = APIClient()
        other.force_login(self.user)
        self.client.force_login(self.user)

        self.client.post(self.url, self._payload())

        self.assertEqual(other.get(reverse("accounts:profile")).status_code, 403)

    def test_wrong_current_password(self):
        self.client.force_authenticate(self.user)
        response = self.client.post(self.url, self._payload(old_password="wrong"))
        self.assertEqual(response.status_code, 400)
        self.assertIn("old_password", response.data)

    def test_mismatched_confirmation(self):
        self.client.force_authenticate(self.user)
        response = self.client.post(
            self.url, self._payload(confirm_password="different")
        )
        self.assertEqual(response.status_code, 400)

    def test_weak_new_password(self):
        self.client.force_authenticate(self.user)
        response = self.client.post(
            self.url, self._payload(new_password="short", confirm_password="short")
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("new_password", response.data)

    def test_new_password_cannot_equal_old(self):
        self.client.force_authenticate(self.user)
        response = self.client.post(
            self.url,
            self._payload(
                new_password=DEFAULT_PASSWORD, confirm_password=DEFAULT_PASSWORD
            ),
        )
        self.assertEqual(response.status_code, 400)

    def test_change_password_is_throttled(self):
        self.client.force_authenticate(self.user)

        for _ in range(5):
            self.client.post(self.url, self._payload(old_password="wrong"))

        self.assertEqual(self.client.post(self.url, self._payload()).status_code, 429)


class AdminTests(BaseAPITestCase):
    def test_admin_add_and_change_user_pages_render_and_create(self):
        admin = User.objects.create_superuser(
            email="root@example.com", password=DEFAULT_PASSWORD
        )
        self.client.force_login(admin)
        device = StaticDevice.objects.create(user=admin, name="test")
        session = self.client.session
        session[DEVICE_ID_SESSION_KEY] = device.persistent_id
        session.save()

        self.assertEqual(
            self.client.get(reverse("admin:accounts_user_changelist")).status_code, 200
        )
        self.assertEqual(
            self.client.get(reverse("admin:accounts_user_add")).status_code, 200
        )

        response = self.client.post(
            reverse("admin:accounts_user_add"),
            {
                "email": "Created.By.Admin@Example.com",
                "usable_password": "true",
                "password1": DEFAULT_PASSWORD,
                "password2": DEFAULT_PASSWORD,
            },
        )
        self.assertEqual(response.status_code, 302)
        created = User.objects.get(email="created.by.admin@example.com")

        change = self.client.get(
            reverse("admin:accounts_user_change", args=[created.pk])
        )
        self.assertEqual(change.status_code, 200)

    def test_staff_helper(self):
        self.assertTrue(create_staff().is_staff)
