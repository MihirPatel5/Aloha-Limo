from pprint import pprint
from typing import Optional


def generate_thumbnail_url(obj, context, field_name: str = "image") -> Optional[str]:
    """
    Returns a thumbnail URL if `width`/`height` are found in the request,
    else returns the original image URL.

    We must rely on a static method (due to Pydantic constraints),
    so we retrieve 'thumbnail_field' from the context (or fallback to "image").
    """
    # Check if the field exists on the model
    image_field_exists = hasattr(obj, field_name)
    if not image_field_exists:
        return None

    image_field = getattr(obj, field_name, None)
    if not image_field:
        return None

    if not context:
        return image_field.url

    # We expect `request` to be in the context for width/height.
    request = context.get("request")
    if not request:
        return image_field.url

    # Grab dynamic width/height set in the request (or from query params)
    width = getattr(request, "width", None)
    height = getattr(request, "height", None)

    try:
        if width and height:
            return image_field.thumbnail[f"{width}x{height}"].url
        else:
            return image_field.url
    except Exception as e:
        print(f"Error generating thumbnail: {e}")
        return image_field.url
