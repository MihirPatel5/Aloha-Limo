# services/initializer.py
from .business_settings import Setting as SettingService


def initialize_settings():
    """Initialize settings in the database using enum values."""
    from rides.models import Setting  # Import here to avoid circular import

    for setting in SettingService:
        Setting.objects.get_or_create(
            key=setting.key,
            defaults={
                'description': setting.description,
                'value': str(setting.default),
                'type': setting.type_.__name__.lower(),
                'group': setting.group.value
            }
        )
