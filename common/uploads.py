import os
import uuid

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def unique_upload_path(folder, filename):
    """
    Build a safe storage path. The client-supplied filename is discarded;
    only a whitelisted extension is kept.
    """
    extension = os.path.splitext(filename)[1].lower()

    if extension not in ALLOWED_EXTENSIONS:
        extension = ""

    return f"{folder}/{uuid.uuid4().hex}{extension}"
