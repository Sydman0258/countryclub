from rest_framework.routers import SimpleRouter

from .views import AmenityViewSet, PropertyImageViewSet, PropertyViewSet

app_name = "properties"

router = SimpleRouter()

# Order matters: fixed prefixes must be registered before the slug routes.
router.register("amenities", AmenityViewSet, basename="amenity")
router.register(
    r"(?P<property_slug>[-\w]+)/images",
    PropertyImageViewSet,
    basename="property-image",
)
router.register("", PropertyViewSet, basename="property")

urlpatterns = router.urls
