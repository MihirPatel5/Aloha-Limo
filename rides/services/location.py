from rides.models import ZipCode


def is_valid_zip_code(zip_code: str) -> bool:
    """Check if a zip code is valid."""
    return ZipCode.objects.filter(zip_code=zip_code).exists()