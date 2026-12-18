from django.conf import settings
from django.core.exceptions import ValidationError
from PIL import Image

ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP"}
MAX_IMAGE_PIXELS = 40_000_000


def validate_image_upload(file):
    """
    Validate an uploaded image at the application boundary.

    Checks the size limit, then opens the file with Pillow and checks the
    *actual* decoded format and dimensions. The filename extension and the
    browser-supplied MIME type are never trusted.
    """
    max_size = settings.MAX_IMAGE_UPLOAD_SIZE

    if file.size > max_size:
        raise ValidationError(
            f"Image is too large. Maximum size is {max_size / 1048576:.1f} MB."
        )

    try:
        file.seek(0)
        image = Image.open(file)
        image_format = image.format
        width, height = image.size
    except Exception:
        raise ValidationError("Upload a valid image file.") from None
    finally:
        file.seek(0)

    if image_format not in ALLOWED_IMAGE_FORMATS:
        raise ValidationError("Only JPEG, PNG and WebP images are allowed.")

    if width * height > MAX_IMAGE_PIXELS:
        raise ValidationError("Image dimensions are too large.")
