"""Validators for the profile image upload (Lab 7).

They are attached to the model field, so they apply to the student upload
page *and* to Django Admin.
"""
from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError

ALLOWED_EXTENSIONS = ("jpg", "jpeg", "png")
ALLOWED_FORMATS = ("JPEG", "PNG")  # real format detected by Pillow
MAX_IMAGE_SIZE = 2 * 1024 * 1024  # 2 MB
MAX_IMAGE_SIZE_MB = MAX_IMAGE_SIZE // (1024 * 1024)


def _is_new_upload(value):
    # Files already stored on disk are not re-validated on every profile save.
    return not getattr(value, "_committed", True)


def validate_image_extension(value):
    if not _is_new_upload(value):
        return
    name = value.name or ""
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise ValidationError(
            "Unsupported file type. Only JPG, JPEG and PNG images are allowed.",
            code="invalid_extension",
        )


def validate_image_size(value):
    if not _is_new_upload(value):
        return
    if value.size > MAX_IMAGE_SIZE:
        size_mb = value.size / (1024 * 1024)
        raise ValidationError(
            f"Image is too large ({size_mb:.1f} MB). "
            f"The maximum allowed size is {MAX_IMAGE_SIZE_MB} MB.",
            code="file_too_large",
        )


def validate_image_content(value):
    """Check the file really is a JPEG/PNG (not e.g. a GIF renamed to .png)."""
    if not _is_new_upload(value):
        return
    try:
        value.file.seek(0)
        with Image.open(value.file) as img:
            detected = img.format
        value.file.seek(0)
    except (UnidentifiedImageError, OSError, ValueError):
        raise ValidationError(
            "This file is not a valid image or is corrupted.", code="invalid_image"
        )
    if detected not in ALLOWED_FORMATS:
        raise ValidationError(
            "The file content is not a JPEG or PNG image, "
            "even though the file name may suggest it is.",
            code="invalid_format",
        )
