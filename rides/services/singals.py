# services/signals.py
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from rides.models import Setting
from .business_settings import Setting as SettingService


@receiver([post_save, post_delete], sender=Setting)
def clear_setting_cache(sender, instance, **kwargs):
    """Clear cache when a setting is updated or deleted."""
    try:
        setting = SettingService[instance.key]
        setting.clear_cache()
    except ValueError:
        # Ignore errors when the setting is not found
        pass

