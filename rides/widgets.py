# myapp/widgets.py
from django.utils.safestring import mark_safe
from versatileimagefield.widgets import SizedImageCenterpointClickDjangoAdminWidget


class LivePreviewSizedImageWidget(SizedImageCenterpointClickDjangoAdminWidget):
    """
    Inherits from the django-versatileimagefield widget, but injects our extra JS.
    We do NOT override the template_name, so it keeps using the default built-in
    'versatile_image.html'.
    """
    class Media:
        # Keep the default CSS/JS from the parent widget...
        css = {
            'all': (
                'versatileimagefield/css/versatileimagefield-djangoadmin.css',
                'rides/css/versatileimagefield_override_live_preview.css',
            )
        }
        js = (
            'versatileimagefield/js/versatileimagefield.js',
            'rides/js/versatileimagefield_override_live_preview.js',
        )
