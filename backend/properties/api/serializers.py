from decimal import Decimal

from django.db import transaction
from rest_framework import serializers

from common.validators import validate_image_upload

from ..models import Amenity, Property, PropertyImage
from ..selectors import with_rating_stats

IMAGE_FIELD_KWARGS = {
    "required": False,
    "allow_null": True,
    "validators": [validate_image_upload],
}


class AmenitySerializer(serializers.ModelSerializer):
    class Meta:
        model = Amenity
        fields = ["id", "name", "icon", "description"]
        read_only_fields = ["id"]


class PropertyImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = PropertyImage
        fields = ["id", "image", "caption", "is_primary", "display_order"]
        read_only_fields = ["id"]
        extra_kwargs = {"image": {"validators": [validate_image_upload]}}

    @staticmethod
    def _clear_primary(prop, exclude_pk=None):
        others = PropertyImage.objects.filter(property=prop, is_primary=True)

        if exclude_pk:
            others = others.exclude(pk=exclude_pk)

        others.update(is_primary=False)

    @transaction.atomic
    def create(self, validated_data):
        if validated_data.get("is_primary"):
            self._clear_primary(validated_data["property"])

        return super().create(validated_data)

    @transaction.atomic
    def update(self, instance, validated_data):
        if validated_data.get("is_primary"):
            self._clear_primary(instance.property, exclude_pk=instance.pk)

        return super().update(instance, validated_data)


class PropertySummarySerializer(serializers.ModelSerializer):
    """Compact representation embedded in bookings and reviews."""

    class Meta:
        model = Property
        fields = ["id", "slug", "name", "location", "cover_image"]
        read_only_fields = fields


class PropertyListSerializer(serializers.ModelSerializer):
    average_rating = serializers.SerializerMethodField()
    review_count = serializers.IntegerField(read_only=True)
    gallery = PropertyImageSerializer(many=True, read_only=True)

    class Meta:
        model = Property
        fields = [
            "id",
            "slug",
            "name",
            "property_type",
            "location",
            "bedrooms",
            "bathrooms",
            "max_guests",
            "price_per_night",
            "cover_image",
            "is_featured",
            "is_available",
            "average_rating",
            "review_count",
            "gallery",
        ]
        read_only_fields = fields

    def get_average_rating(self, obj):
        value = getattr(obj, "average_rating", None)
        return round(float(value), 1) if value is not None else None


class PropertyDetailSerializer(PropertyListSerializer):
    amenities = AmenitySerializer(many=True, read_only=True)
    gallery = PropertyImageSerializer(many=True, read_only=True)

    class Meta(PropertyListSerializer.Meta):
        fields = PropertyListSerializer.Meta.fields + [
            "about",
            "features",
            "key_facts",
            "amenities",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class PropertyWriteSerializer(serializers.ModelSerializer):
    features = serializers.ListField(
        child=serializers.CharField(max_length=200),
        required=False,
        max_length=30,
    )
    key_facts = serializers.ListField(
        child=serializers.CharField(max_length=200),
        required=False,
        max_length=30,
    )
    amenities = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=Amenity.objects.all(),
        required=False,
    )

    class Meta:
        model = Property
        fields = [
            "id",
            "slug",
            "name",
            "property_type",
            "location",
            "bedrooms",
            "bathrooms",
            "max_guests",
            "price_per_night",
            "about",
            "features",
            "key_facts",
            "amenities",
            "cover_image",
            "is_featured",
            "is_available",
        ]
        # The slug is generated once and then kept stable so URLs don't break.
        read_only_fields = ["id", "slug"]
        extra_kwargs = {
            "cover_image": IMAGE_FIELD_KWARGS,
            "bedrooms": {"max_value": 50},
            "bathrooms": {"max_value": 50},
            "max_guests": {"min_value": 1, "max_value": 100},
            "price_per_night": {
                "min_value": Decimal("0.01"),
                "max_value": Decimal("1000000.00"),
            },
        }

    def validate_name(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError("Name cannot be blank.")

        return value

    def to_representation(self, instance):
        # Re-fetch with rating annotations so the response matches the
        # detail endpoint exactly.
        fresh = with_rating_stats(
            Property.objects.prefetch_related("amenities", "gallery")
        ).get(pk=instance.pk)

        return PropertyDetailSerializer(fresh, context=self.context).data
