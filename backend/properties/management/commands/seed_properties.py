"""
Load the Country Club sample collection (six homes) into the database.

    poetry run python manage.py seed_properties            # with stock photos
    poetry run python manage.py seed_properties --no-images

Safe to run more than once: a property that already exists (same name) is left
alone, so edits made in the admin are never overwritten. Photos are only added
to properties that have none yet. Photos come from Pexels (free to use) and are
downloaded once into MEDIA_ROOT; if a download fails the property is still
created and the website falls back to its own illustration.
"""

import urllib.request
from decimal import Decimal

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand

from common.validators import validate_image_upload
from properties.models import Amenity, Property, PropertyImage


def pexels(photo_id, ext="jpeg"):
    return (
        f"https://images.pexels.com/photos/{photo_id}/pexels-photo-{photo_id}.{ext}"
        "?auto=compress&cs=tinysrgb&w=1600"
    )


LOCATION = "Country Club estate"

PROPERTIES = [
    {
        "name": "Orchard House",
        "property_type": "villa",
        "bedrooms": 4,
        "bathrooms": 4,
        "max_guests": 8,
        "price_per_night": "1450.00",
        "is_featured": True,
        "about": (
            "A stone and cedar villa set inside the old orchard. Mornings start on "
            "the south porch with coffee delivered at the hour you choose, and "
            "evenings end at the long table beside the fireplace. The first tee is "
            "a five minute walk through the trees."
        ),
        "features": ["Four bedrooms between the apple rows and the first fairway."],
        "key_facts": ["Five minute walk to the first tee", "Golf cart included"],
        "amenities": [
            "Wood fireplace",
            "Chef's kitchen",
            "Soaking tub",
            "Heated porch",
            "Private fire pit",
            "Fairway access",
            "Daily housekeeping",
            "In-villa breakfast",
            "Golf cart included",
        ],
        "photos": [
            (pexels(7746913), "Stone villas on the estate"),
            (pexels(7174398), "Terrace with a fireplace under the roof"),
            (pexels(13871296), "Patio with a stone fire pit"),
        ],
    },
    {
        "name": "The Ridge Villa",
        "property_type": "villa",
        "bedrooms": 2,
        "bathrooms": 3,
        "max_guests": 4,
        "price_per_night": "1980.00",
        "is_featured": True,
        "about": (
            "Built on the highest shelf of the estate, The Ridge faces west. The "
            "living room opens onto a terrace that holds the last light longer than "
            "anywhere else on the property. Two bedrooms, a library loft and a "
            "plunge pool that stays warm into November."
        ),
        "features": ["Glass on three sides, with the whole valley below it."],
        "key_facts": ["West-facing terrace", "Heated plunge pool"],
        "amenities": [
            "Plunge pool",
            "West terrace",
            "Outdoor shower",
            "Library loft",
            "Wood fireplace",
            "Telescope",
            "Private chef on request",
            "Daily housekeeping",
        ],
        "photos": [
            (pexels(1488267, "png"), "Modern villa with a pool"),
            (pexels(1106479), "Terrace with a hillside view"),
        ],
    },
    {
        "name": "Fernhollow",
        "property_type": "cottage",
        "bedrooms": 1,
        "bathrooms": 1,
        "max_guests": 2,
        "price_per_night": "690.00",
        "is_featured": True,
        "about": (
            "Low ceilings, deep windows and the sound of water. Fernhollow is the "
            "smallest place we offer and the one guests book again first. A "
            "hammock, a clawfoot tub and a stack of dry kindling are waiting."
        ),
        "features": ["A quiet cottage for two beside the creek."],
        "key_facts": ["Creekside hammock", "Trail from the door"],
        "amenities": [
            "Clawfoot tub",
            "Wood stove",
            "Record player",
            "Creekside hammock",
            "Trail from the door",
            "Breakfast basket",
        ],
        "photos": [
            (pexels(8092379), "Wooden cottage among autumn leaves"),
            (pexels(8092393), "Rustic pergola and stone steps"),
        ],
    },
    {
        "name": "Bramble Lodge",
        "property_type": "villa",
        "bedrooms": 6,
        "bathrooms": 6,
        "max_guests": 12,
        "price_per_night": "3200.00",
        "is_featured": False,
        "about": (
            "The largest home on the land, with a great room that seats twenty, a "
            "screened dining porch and a games barn across the lawn. Bramble Lodge "
            "comes with a dedicated host who knows the property and your plans."
        ),
        "features": [
            "Six bedrooms for a family, a wedding party or a long weekend of friends."
        ],
        "key_facts": ["Great room seats twenty", "Dedicated host"],
        "amenities": [
            "Great room",
            "Two kitchens",
            "Games barn",
            "Heated pool",
            "Dedicated host",
            "Daily housekeeping",
            "Private chef on request",
        ],
        "photos": [
            (pexels(7746922), "Wooden lodges in a mountain landscape"),
            (pexels(34648646), "Rustic log lodge"),
            (pexels(6875534), "Villas encircling a quiet lake"),
        ],
    },
    {
        "name": "Meadowlight",
        "property_type": "villa",
        "bedrooms": 3,
        "bathrooms": 3,
        "max_guests": 6,
        "price_per_night": "1180.00",
        "is_featured": False,
        "about": (
            "Bright, simple and close to the spa. Meadowlight has wide doors on "
            "every side, an outdoor kitchen and a bell that calls guests to the "
            "meadow supper on Saturdays."
        ),
        "features": ["Three bedrooms facing the wildflower meadow."],
        "key_facts": ["Outdoor kitchen", "Close to the spa"],
        "amenities": [
            "Outdoor kitchen",
            "Meadow terrace",
            "Wood fireplace",
            "Spa path",
            "Daily housekeeping",
        ],
        "photos": [
            (pexels(7746911), "Wooden house with a garden path"),
            (pexels(8092381), "Garden pavilion for outdoor suppers"),
        ],
    },
    {
        "name": "Stonecrop",
        "property_type": "cottage",
        "bedrooms": 2,
        "bathrooms": 2,
        "max_guests": 4,
        "price_per_night": "840.00",
        "is_featured": False,
        "about": (
            "Thick walls, oak beams and a kitchen built around a farmhouse table. "
            "Stonecrop sits beside the kitchen garden, so dinner can begin with "
            "whatever is ripe that morning."
        ),
        "features": ["Two bedrooms in a restored stone barn."],
        "key_facts": ["Beside the kitchen garden", "Farmhouse table"],
        "amenities": [
            "Farmhouse kitchen",
            "Wood stove",
            "Kitchen garden",
            "Fire pit",
            "Breakfast basket",
        ],
        "photos": [
            (pexels(38552682), "Stone building with oak beams"),
            (pexels(13871296), "Fire pit and wooden benches"),
        ],
    },
]


def download(url):
    if not url.startswith("https://"):
        raise ValueError("Only https downloads are allowed.")

    request = urllib.request.Request(
        url, headers={"User-Agent": "countryclub-seed/1.0"}
    )
    with urllib.request.urlopen(request, timeout=20) as response:  # noqa: S310  # nosec B310
        return response.read()


class Command(BaseCommand):
    help = "Create the sample properties (and their stock photos) if they do not exist."

    def add_arguments(self, parser):
        parser.add_argument(
            "--no-images",
            action="store_true",
            help="Skip downloading stock photos (useful offline and in tests).",
        )

    def handle(self, *args, **options):
        with_images = not options["no_images"]

        for spec in PROPERTIES:
            prop = Property.objects.filter(name=spec["name"]).first()
            created = prop is None

            if created:
                prop = Property.objects.create(
                    name=spec["name"],
                    property_type=spec["property_type"],
                    location=LOCATION,
                    bedrooms=spec["bedrooms"],
                    bathrooms=spec["bathrooms"],
                    max_guests=spec["max_guests"],
                    price_per_night=Decimal(spec["price_per_night"]),
                    about=spec["about"],
                    features=spec["features"],
                    key_facts=spec["key_facts"],
                    is_featured=spec["is_featured"],
                )
                amenities = [
                    Amenity.objects.get_or_create(name=name)[0]
                    for name in spec["amenities"]
                ]
                prop.amenities.set(amenities)

            self.stdout.write(f"{'Created' if created else 'Kept'} {prop.name}")

            if with_images and not prop.cover_image and not prop.gallery.exists():
                self._add_photos(prop, spec["photos"])

    def _add_photos(self, prop, photos):
        """First photo becomes the cover; the rest fill the gallery."""
        for index, (url, caption) in enumerate(photos):
            name = f"{prop.slug}-{index}.jpg"

            try:
                data = download(url)
                validate_image_upload(ContentFile(data, name=name))
            except Exception as exc:  # network or invalid image: never block seeding
                self.stderr.write(f"  Skipped photo {index + 1} for {prop.name}: {exc}")
                continue

            if not prop.cover_image:
                prop.cover_image.save(name, ContentFile(data), save=True)
                continue

            PropertyImage.objects.create(
                property=prop,
                image=ContentFile(data, name=name),
                caption=caption,
                display_order=index,
            )
