from rest_framework import serializers

from common.exceptions import Conflict
from properties.api.serializers import PropertySummarySerializer
from properties.models import Property

from .. import services
from ..models import Booking


class GuestSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    email = serializers.EmailField(read_only=True)
    first_name = serializers.CharField(read_only=True)
    last_name = serializers.CharField(read_only=True)


class BookingSerializer(serializers.ModelSerializer):
    """Read representation. Every field is server-controlled."""

    property = PropertySummarySerializer(read_only=True)
    guest = GuestSerializer(source="user", read_only=True)
    nights = serializers.SerializerMethodField()

    class Meta:
        model = Booking
        fields = [
            "id",
            "property",
            "guest",
            "check_in",
            "check_out",
            "nights",
            "guests",
            "total_price",
            "status",
            "special_requests",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_nights(self, obj):
        return services.nights_between(obj.check_in, obj.check_out)


class BookingCreateSerializer(serializers.Serializer):
    """
    Input for creating a booking. Only the stay details are accepted:
    owner, price and status are set by the server.
    """

    property = serializers.SlugRelatedField(
        slug_field="slug",
        queryset=Property.objects.filter(is_available=True),
    )
    check_in = serializers.DateField()
    check_out = serializers.DateField()
    guests = serializers.IntegerField(min_value=1)
    special_requests = serializers.CharField(
        max_length=1000, required=False, allow_blank=True
    )

    def validate(self, attrs):
        errors = services.validate_stay(
            attrs["property"],
            attrs["check_in"],
            attrs["check_out"],
            attrs["guests"],
        )

        if errors:
            raise serializers.ValidationError(errors)

        return attrs

    def create(self, validated_data):
        try:
            return services.create_booking(
                user=self.context["request"].user,
                property_id=validated_data["property"].pk,
                check_in=validated_data["check_in"],
                check_out=validated_data["check_out"],
                guests=validated_data["guests"],
                special_requests=validated_data.get("special_requests", ""),
            )
        except services.BookingValidationError as exc:
            raise serializers.ValidationError(exc.errors) from exc
        except services.BookingConflict as exc:
            raise Conflict(str(exc)) from exc

    def to_representation(self, instance):
        return BookingSerializer(instance, context=self.context).data


class AvailabilityQuerySerializer(serializers.Serializer):
    property = serializers.SlugRelatedField(
        slug_field="slug",
        queryset=Property.objects.filter(is_available=True),
    )
    check_in = serializers.DateField()
    check_out = serializers.DateField()
    guests = serializers.IntegerField(min_value=1, required=False, default=1)

    def validate(self, attrs):
        errors = services.validate_stay(
            attrs["property"],
            attrs["check_in"],
            attrs["check_out"],
            attrs["guests"],
        )

        if errors:
            raise serializers.ValidationError(errors)

        return attrs
