from django.db import models
from django.utils.text import slugify

from common.models import TimeStampedModel
from common.uploads import unique_upload_path

# Slugs that would collide with fixed routes under /api/properties/.
RESERVED_SLUGS = {"amenities"}


def property_cover_path(instance, filename):
    return unique_upload_path("properties/covers", filename)


def property_gallery_path(instance, filename):
    return unique_upload_path("properties/gallery", filename)


class Property(TimeStampedModel):
    class PropertyType(models.TextChoices):
        VILLA = "villa", "Villa"
        COTTAGE = "cottage", "Cottage"
        SUITE = "suite", "Suite"
        CABIN = "cabin", "Cabin"
        RESORT = "resort", "Resort"

    name = models.CharField(max_length=200)

    slug = models.SlugField(max_length=220, unique=True, blank=True)

    property_type = models.CharField(
        max_length=20, choices=PropertyType.choices, default=PropertyType.VILLA
    )

    location = models.CharField(max_length=255)

    bedrooms = models.PositiveIntegerField(default=2)
    bathrooms = models.PositiveIntegerField(default=2)
    max_guests = models.PositiveIntegerField(default=4)

    price_per_night = models.DecimalField(max_digits=12, decimal_places=2)

    about = models.TextField()

    features = models.JSONField(default=list, blank=True)
    key_facts = models.JSONField(default=list, blank=True)

    amenities = models.ManyToManyField("Amenity", related_name="properties", blank=True)

    cover_image = models.ImageField(
        upload_to=property_cover_path, null=True, blank=True
    )

    is_featured = models.BooleanField(default=False)
    is_available = models.BooleanField(default=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "Properties"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(price_per_night__gt=0),
                name="property_price_per_night_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(max_guests__gte=1),
                name="property_max_guests_at_least_one",
            ),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name)
            slug = base_slug
            counter = 1

            while (
                slug in RESERVED_SLUGS
                or Property.objects.filter(slug=slug).exclude(pk=self.pk).exists()
            ):
                slug = f"{base_slug}-{counter}"
                counter += 1

            self.slug = slug

        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Amenity(TimeStampedModel):
    name = models.CharField(max_length=100, unique=True)

    icon = models.CharField(
        max_length=100, blank=True, help_text="Optional frontend icon identifier."
    )

    description = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return self.name


class PropertyImage(TimeStampedModel):
    property = models.ForeignKey(
        Property, on_delete=models.CASCADE, related_name="gallery"
    )

    image = models.ImageField(upload_to=property_gallery_path)

    caption = models.CharField(max_length=200, blank=True)

    is_primary = models.BooleanField(default=False)

    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["display_order", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["property"],
                condition=models.Q(is_primary=True),
                name="unique_primary_image_per_property",
            )
        ]

    def __str__(self):
        return f"{self.property.name} - Image {self.pk}"
