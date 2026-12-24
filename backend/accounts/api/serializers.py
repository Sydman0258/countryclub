from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError
from django.utils import timezone
from rest_framework import serializers
from rest_framework.exceptions import Throttled

from common.validators import validate_image_upload

# Resolve the configured user model once so every serializer uses the same
# model, including custom user models supplied by the project settings.
User = get_user_model()


def _validate_password_for(password, user):
    """Run Django's password validators against a specific user.

    Passing the user is important because Django's similarity validator compares
    the candidate password with fields such as the user's email and name.
    """
    try:
        validate_password(password, user=user)
    except DjangoValidationError as exc:
        # DRF expects a serializers.ValidationError, and list(exc.messages)
        # preserves all of Django's validator failures instead of only the first.
        raise serializers.ValidationError(list(exc.messages)) from exc


class RegisterSerializer(serializers.ModelSerializer):
    # These fields are accepted on input but deliberately excluded from
    # serialized output so passwords never leak through the API response.
    password = serializers.CharField(
        write_only=True,
        required=True,
        style={"input_type": "password"},
    )
    confirm_password = serializers.CharField(
        write_only=True,
        required=True,
        style={"input_type": "password"},
    )

    class Meta:
        model = User
        # confirm_password is intentionally present in fields because it is
        # used for validation, even though it is removed before creating a user.
        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "phone_number",
            "password",
            "confirm_password",
        ]
        read_only_fields = ["id"]
        extra_kwargs = {
            # The model may have an email validator, but this serializer performs
            # a case-insensitive uniqueness check in validate_email().
            "email": {"validators": []},
        }

    def validate_email(self, value):
        # Normalize before checking and storing so equivalent addresses cannot
        # bypass uniqueness checks merely by changing case or surrounding spaces.
        value = value.strip().lower()

        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")

        return value

    def validate(self, attrs):
        # Compare the two password inputs before doing any expensive validation.
        # A field-specific error makes the mismatch easy for a client to display.
        if attrs["password"] != attrs["confirm_password"]:
            raise serializers.ValidationError(
                {"confirm_password": "Passwords do not match."}  # nosec B105
            )

        # Build a temporary unsaved user for Django's password similarity
        # validators. It contains the submitted identity fields, but is never
        # persisted; only the password validation result is used.
        candidate = User(
            email=attrs.get("email", ""),
            first_name=attrs.get("first_name", ""),
            last_name=attrs.get("last_name", ""),
        )

        try:
            _validate_password_for(attrs["password"], candidate)
        except serializers.ValidationError as exc:
            # Re-wrap the error under the password field so clients know exactly
            # which submitted value failed validation.
            raise serializers.ValidationError({"password": exc.detail}) from exc

        return attrs

    def create(self, validated_data):
        # confirm_password is only a validation aid and must not be passed to
        # the user model's create_user() method.
        validated_data.pop("confirm_password")
        # create_user() accepts the raw password and hashes it internally.
        password = validated_data.pop("password")

        try:
            return User.objects.create_user(
                password=password,
                **validated_data,
            )
        except IntegrityError as exc:
            # A database-level race can still occur after validate_email() checks
            # uniqueness, so translate that constraint failure into a friendly
            # API validation error.
            raise serializers.ValidationError(
                {"email": "A user with this email already exists."}
            ) from exc


class LoginSerializer(serializers.Serializer):
    # Login is a plain Serializer rather than a ModelSerializer because its
    # output is a validated user object, not a direct representation of a model.
    email = serializers.EmailField()
    password = serializers.CharField(
        write_only=True,
        style={"input_type": "password"},
        trim_whitespace=False,
    )

    def validate(self, attrs):
        # Authentication backends may be case-sensitive, so normalize the email
        # before passing it to authenticate().
        email = attrs["email"].strip().lower()

        # DRF's request wrapper exposes the underlying Django request through
        # _request. Axes and Django authentication both need that raw request.
        request = self.context["request"]._request
        user = authenticate(request=request, email=email, password=attrs["password"])

        # Axes can lock out an account before authentication returns. Surface
        # that state as throttling rather than as a generic credential failure.
        if getattr(request, "axes_locked_out", False):
            raise Throttled(detail="Too many failed attempts. Try again later.")

        # Use a generic error to avoid revealing account information.
        if user is None:
            raise serializers.ValidationError("Invalid email or password.")

        # Store the authenticated user on the validated data so the view can
        # access it without re-running authentication.
        attrs["user"] = user
        return attrs


class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "phone_number",
            "profile_image",
            "date_of_birth",
        ]
        read_only_fields = ["id", "email"]
        extra_kwargs = {
            "profile_image": {
                # Profile images are optional and may be explicitly cleared with
                # null; validate_image_upload handles non-null uploaded files.
                "required": False,
                "allow_null": True,
                "validators": [validate_image_upload],
            },
        }

    def validate_date_of_birth(self, value):
        # A future date of birth is nonsensical and should be rejected at the
        # serializer boundary rather than saved to the database.
        if value and value > timezone.localdate():
            raise serializers.ValidationError("Date of birth cannot be in the future.")

        return value


class ChangePasswordSerializer(serializers.Serializer):
    # Password fields are write-only so submitted values are never returned
    # in serialized responses.
    old_password = serializers.CharField(
        required=True,
        write_only=True,
    )
    new_password = serializers.CharField(
        required=True,
        write_only=True,
    )
    confirm_password = serializers.CharField(
        required=True,
        write_only=True,
    )

    def validate_old_password(self, value):
        # The authenticated user comes from the request context because this
        # serializer is not tied to a model instance.
        user = self.context["request"].user

        if not user.check_password(value):
            raise serializers.ValidationError("Your current password is incorrect.")

        return value

    def validate_new_password(self, value):
        # Pass the authenticated user to Django's validators so password
        # similarity checks can inspect the user's existing profile fields.
        _validate_password_for(
            value,
            self.context["request"].user,
        )
        return value

    def validate(self, attrs):
        # Confirm-password validation is object-level because it compares two
        # independently validated fields.
        if attrs["new_password"] != attrs["confirm_password"]:
            raise serializers.ValidationError(
                {"confirm_password": "Passwords do not match."}  # nosec B105
            )

        if attrs["new_password"] == attrs["old_password"]:
            raise serializers.ValidationError(
                {"new_password": "New password must differ from the current one."}  # nosec B105
            )

        return attrs

    def save(self, **kwargs):
        # This serializer owns the password update, so it sets the password
        # through Django's API to ensure the new value is hashed.
        user = self.context["request"].user

        user.set_password(self.validated_data["new_password"])
        # Only update password to avoid writing unrelated in-memory field values.
        user.save(update_fields=["password"])

        return user
