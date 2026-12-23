import hashlib

from django.contrib import admin
from django.http import HttpResponse
from rest_framework.throttling import SimpleRateThrottle


def _digest(value):
    return hashlib.sha256(value.strip().lower().encode()).hexdigest()


class LoginAccountThrottle(SimpleRateThrottle):
    """Limit guesses against one account, however many addresses they come from."""

    scope = "login-account"

    def get_cache_key(self, request, view):
        data = request.data
        email = data.get("email") if hasattr(data, "get") else None

        if not isinstance(email, str) or not email.strip():
            return None

        return self.cache_format % {"scope": self.scope, "ident": _digest(email)}


class AdminLoginThrottle(SimpleRateThrottle):
    scope = "admin-login"

    def get_cache_key(self, request, view):
        return self.cache_format % {
            "scope": self.scope,
            "ident": self.get_ident(request),
        }


def throttled_admin_login(request):
    """Django's admin login has no rate limit of its own."""
    if request.method == "POST" and not AdminLoginThrottle().allow_request(
        request, None
    ):
        return HttpResponse("Too many attempts. Try again shortly.", status=429)

    return admin.site.login(request)
