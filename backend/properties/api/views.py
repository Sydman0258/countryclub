from django.conf import settings
from django.db.models import ProtectedError, Q
from django.shortcuts import get_object_or_404
from rest_framework import serializers, viewsets
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser

from bookings.services import filter_available
from common.exceptions import Conflict
from common.permissions import IsStaffOrReadOnly

from ..models import Amenity, Property, PropertyImage
from ..selectors import visible_properties, with_rating_stats
from .serializers import (
    AmenitySerializer,
    PropertyDetailSerializer,
    PropertyImageSerializer,
    PropertyListSerializer,
    PropertyWriteSerializer,
)

ORDERING_CHOICES = [
    "price_per_night",
    "-price_per_night",
    "name",
    "-name",
    "created_at",
    "-created_at",
    "average_rating",
    "-average_rating",
]


class PropertyFilterSerializer(serializers.Serializer):
    """Validates list query parameters so bad input returns 400, not 500."""

    property_type = serializers.ChoiceField(
        choices=Property.PropertyType.choices, required=False
    )
    min_price = serializers.DecimalField(
        max_digits=12, decimal_places=2, min_value=0, required=False
    )
    max_price = serializers.DecimalField(
        max_digits=12, decimal_places=2, min_value=0, required=False
    )
    guests = serializers.IntegerField(min_value=1, required=False)
    # ChoiceField, not BooleanField: DRF treats a missing boolean in a
    # query string as False, which would silently filter results.
    featured = serializers.ChoiceField(choices=["true", "false"], required=False)
    search = serializers.CharField(max_length=100, required=False)
    check_in = serializers.DateField(required=False)
    check_out = serializers.DateField(required=False)
    ordering = serializers.ChoiceField(choices=ORDERING_CHOICES, required=False)

    def validate(self, attrs):
        check_in = attrs.get("check_in")
        check_out = attrs.get("check_out")

        if bool(check_in) != bool(check_out):
            raise serializers.ValidationError(
                "Provide both check_in and check_out to filter by availability."
            )

        if check_in and check_out <= check_in:
            raise serializers.ValidationError(
                {"check_out": "Check-out must be after check-in."}
            )

        min_price, max_price = attrs.get("min_price"), attrs.get("max_price")

        if min_price is not None and max_price is not None and min_price > max_price:
            raise serializers.ValidationError(
                {"min_price": "min_price cannot exceed max_price."}
            )

        return attrs


class PropertyViewSet(viewsets.ModelViewSet):
    """
    Public, read-only catalogue of properties; staff manage it.

    Lookup is by slug. Non-staff users only see properties with
    ``is_available=True``.
    """

    lookup_field = "slug"
    lookup_value_regex = r"[-\w]+"
    permission_classes = [IsStaffOrReadOnly]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get_serializer_class(self):
        if self.action == "list":
            return PropertyListSerializer

        if self.action == "retrieve":
            return PropertyDetailSerializer

        return PropertyWriteSerializer

    def get_queryset(self):
        queryset = visible_properties(self.request.user)

        if self.action == "retrieve":
            return with_rating_stats(queryset).prefetch_related("amenities", "gallery")

        if self.action == "list":
            return self._apply_filters(
                with_rating_stats(queryset).prefetch_related("gallery")
            )

        return queryset

    def _apply_filters(self, queryset):
        params = PropertyFilterSerializer(data=self.request.query_params)
        params.is_valid(raise_exception=True)
        data = params.validated_data

        if "property_type" in data:
            queryset = queryset.filter(property_type=data["property_type"])

        if "min_price" in data:
            queryset = queryset.filter(price_per_night__gte=data["min_price"])

        if "max_price" in data:
            queryset = queryset.filter(price_per_night__lte=data["max_price"])

        if "guests" in data:
            queryset = queryset.filter(max_guests__gte=data["guests"])

        if "featured" in data:
            queryset = queryset.filter(is_featured=data["featured"] == "true")

        if "search" in data:
            term = data["search"].strip()
            queryset = queryset.filter(
                Q(name__icontains=term) | Q(location__icontains=term)
            )

        if "check_in" in data:
            queryset = filter_available(queryset, data["check_in"], data["check_out"])

        # "id" as tie-breaker keeps pagination stable.
        return queryset.order_by(data.get("ordering", "-created_at"), "id")

    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError as exc:
            raise Conflict(
                "This property has bookings and cannot be deleted. "
                "Mark it as unavailable instead."
            ) from exc


class AmenityViewSet(viewsets.ModelViewSet):
    serializer_class = AmenitySerializer
    permission_classes = [IsStaffOrReadOnly]
    queryset = Amenity.objects.order_by("name")


class PropertyImageViewSet(viewsets.ModelViewSet):
    """Gallery images of one property: public read, staff write."""

    serializer_class = PropertyImageSerializer
    permission_classes = [IsStaffOrReadOnly]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get_property(self):
        if not hasattr(self, "_property"):
            self._property = get_object_or_404(
                visible_properties(self.request.user),
                slug=self.kwargs["property_slug"],
            )

        return self._property

    def get_queryset(self):
        return PropertyImage.objects.filter(property=self.get_property())

    def perform_create(self, serializer):
        prop = self.get_property()

        if prop.gallery.count() >= settings.MAX_GALLERY_IMAGES:
            raise serializers.ValidationError(
                f"A property can have at most {settings.MAX_GALLERY_IMAGES} "
                "gallery images."
            )

        serializer.save(property=prop)
