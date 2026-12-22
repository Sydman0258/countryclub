import re

from django.core.exceptions import ValidationError

_PHONE_RE = re.compile(r"^\+?[0-9\s\-()]{7,20}$")


def validate_phone_number(value):
    if value and not _PHONE_RE.match(value):
        raise ValidationError("Enter a valid phone number.")
