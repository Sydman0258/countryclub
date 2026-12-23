from django.db import IntegrityError
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied

from bookings.models import Booking
from properties.models import Property

from ..models import Review


class ReviewSerializer(serializers.ModelSerializer):
    """
    Guests write ``property`` (slug on create), ``rating``, ``title`` and
    ``comment``. Author, verification, approval and the linked booking are
    set by the server and can never be supplied by the client.
    """

    property = serializers.SlugRelatedField(
        slug_field="slug", queryset=Property.objects.all()
    )
    author = serializers.SerializerMethodField()

    class Meta:
        model = Review
        fields = [
            "id",
            "property",
            "author",
            "rating",
            "title",
            "comment",
            "is_verified",
            "is_approved",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "author",
            "is_verified",
            "is_approved",
            "created_at",
            "updated_at",
        ]
        extra_kwargs = {"comment": {"max_length": 5000}}

    def get_author(self, obj):
        # Privacy: never expose the reviewer's email.
        first = obj.user.first_name.strip()
        last = obj.user.last_name.strip()

        if not first:
            return "Guest"

        return f"{first} {last[:1]}." if last else first

    def validate_title(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError("Title cannot be blank.")

        return value

    def validate_comment(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError("Comment cannot be blank.")

        return value

    def validate(self, attrs):
        if self.instance is not None:
            # The property of an existing review is fixed.
            if "property" in attrs and attrs["property"] != self.instance.property:
                raise serializers.ValidationError(
                    {"property": "The property of a review cannot be changed."}
                )

            return attrs

        user = self.context["request"].user
        prop = attrs["property"]

        if Review.objects.filter(user=user, property=prop).exists():
            raise serializers.ValidationError(
                {"property": "You have already reviewed this property."}
            )

        stay = (
            Booking.objects.filter(
                user=user,
                property=prop,
                status=Booking.BookingStatus.COMPLETED,
            )
            .order_by("-check_out")
            .first()
        )

        if stay is None:
            raise PermissionDenied(
                "You can only review a property after a completed stay."
            )

        attrs["booking"] = stay
        return attrs

    def create(self, validated_data):
        try:
            return Review.objects.create(
                user=self.context["request"].user,
                is_verified=True,
                is_approved=False,
                **validated_data,
            )
        except IntegrityError as exc:
            # Concurrent duplicate; the unique constraint caught it.
            raise serializers.ValidationError(
                {"property": "You have already reviewed this property."}
            ) from exc

    def update(self, instance, validated_data):
        validated_data.pop("property", None)
        # Edited content must be moderated again.
        validated_data["is_approved"] = False
        return super().update(instance, validated_data)
