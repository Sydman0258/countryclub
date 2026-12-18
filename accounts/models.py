from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models.functions import Lower

from common.uploads import unique_upload_path

from .managers import CustomUserManager
from .validators import validate_phone_number


def profile_image_path(instance, filename):
    return unique_upload_path("accounts/profiles", filename)


class User(AbstractUser):
    username = None

    email = models.EmailField(unique=True, max_length=254)

    phone_number = models.CharField(
        max_length=20, blank=True, validators=[validate_phone_number]
    )

    date_of_birth = models.DateField(null=True, blank=True)

    profile_image = models.ImageField(
        upload_to=profile_image_path, null=True, blank=True
    )

    objects = CustomUserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        verbose_name = "user"
        verbose_name_plural = "users"
        constraints = [
            # Emails are stored lowercase; this also makes the database
            # reject case-variant duplicates written by any other path.
            models.UniqueConstraint(Lower("email"), name="unique_user_email_ci")
        ]

    def __str__(self):
        return self.email
