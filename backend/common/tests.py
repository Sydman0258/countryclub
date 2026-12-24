from django.test import override_settings

from common.testing import (
    DEFAULT_PASSWORD,
    BaseAPITestCase,
    create_property,
    create_user,
    future,
)

LOGIN = "/api/accounts/login/"
BAD_PASSWORD = "wrong"  # nosec B105


class SecurityTests(BaseAPITestCase):
    def test_spoofed_forwarded_for_does_not_reset_login_limit(self):
        codes = [
            self.client.post(
                LOGIN,
                {"email": f"u{i}@example.com", "password": BAD_PASSWORD},
                HTTP_X_FORWARDED_FOR=f"10.0.0.{i}",
            ).status_code
            for i in range(11)
        ]
        self.assertEqual(codes[-1], 429)

    def test_one_account_is_locked_across_addresses(self):
        codes = [
            self.client.post(
                LOGIN,
                {"email": "victim@example.com", "password": BAD_PASSWORD},
                REMOTE_ADDR=f"10.0.0.{i}",
            ).status_code
            for i in range(6)
        ]
        self.assertEqual(codes, [400] * 4 + [429] * 2)

    def test_non_object_login_body_is_rejected_cleanly(self):
        response = self.client.post(LOGIN, ["x"], format="json")
        self.assertEqual(response.status_code, 400)

    def test_admin_login_is_limited(self):
        codes = [
            self.client.post(
                "/admin/login/", {"username": "a", "password": BAD_PASSWORD}
            ).status_code
            for _ in range(11)
        ]
        self.assertEqual(codes[-1], 429)

    def test_register_and_login_require_csrf_token(self):
        client = self.client_class(enforce_csrf_checks=True)
        for url in (LOGIN, "/api/accounts/register/"):
            self.assertEqual(client.post(url, {}).status_code, 403, url)

    def test_register_works_with_csrf_token(self):
        client = self.client_class(enforce_csrf_checks=True)
        token = client.get("/api/accounts/csrf/").json()["csrfToken"]
        response = client.post(
            "/api/accounts/register/",
            {
                "email": "new@example.com",
                "password": DEFAULT_PASSWORD,
                "confirm_password": DEFAULT_PASSWORD,
            },
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(response.status_code, 201)

    @override_settings(BOOKING_MAX_PENDING=2)
    def test_pending_bookings_are_capped(self):
        prop = create_property()
        self.client.force_authenticate(create_user())
        codes = [
            self.client.post(
                "/api/bookings/",
                {
                    "property": prop.slug,
                    "check_in": future(day),
                    "check_out": future(day + 2),
                    "guests": 1,
                },
            ).status_code
            for day in (10, 20, 30)
        ]
        self.assertEqual(codes, [201, 201, 409])
