from django.urls import reverse
from django_otp.plugins.otp_static.models import StaticDevice

from common.testing import DEFAULT_PASSWORD, BaseAPITestCase, create_user


class LoginLockoutTests(BaseAPITestCase):
    def attempt(self, password, ip):
        return self.client.post(
            reverse("accounts:login"),
            {"email": "guest@example.com", "password": password},
            HTTP_X_FORWARDED_FOR=ip,
        )

    def test_locks_account_despite_rotating_ip(self):
        create_user("guest@example.com")

        for i in range(4):
            self.assertEqual(self.attempt("wrong", f"10.0.0.{i}").status_code, 400)

        self.assertEqual(self.attempt("wrong", "10.0.0.8").status_code, 429)
        self.assertEqual(self.attempt(DEFAULT_PASSWORD, "10.0.0.9").status_code, 429)


class AdminSecurityTests(BaseAPITestCase):
    def setUp(self):
        super().setUp()
        self.user = create_user("s@example.com", is_staff=True, is_superuser=True)

    def test_admin_login_is_locked_after_failures(self):
        data = {"username": "s@example.com", "password": "wrong"}
        codes = [self.client.post("/admin/login/", data).status_code for _ in range(5)]
        self.assertEqual(codes[-1], 429)

    def test_password_alone_cannot_open_admin(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get("/admin/").status_code, 302)

    def test_password_and_code_open_admin(self):
        device = StaticDevice.objects.create(user=self.user, name="backup")
        device.token_set.create(token="abcdefgh")
        self.client.post(
            "/admin/login/",
            {
                "username": "s@example.com",
                "password": DEFAULT_PASSWORD,
                "otp_device": device.persistent_id,
                "otp_token": "abcdefgh",
            },
        )
        self.assertEqual(self.client.get("/admin/").status_code, 200)
