import logging

from versatileimagefield.fields import VersatileImageField as BaseVersatileImageField
from versatileimagefield.files import VersatileImageFieldFile
from django.core.files.storage import default_storage

logger = logging.getLogger(__name__)


class SafeVersatileImageFieldFile(VersatileImageFieldFile):
    def delete(self, save=True):
        """Override delete to handle missing files"""
        # Delete all created images
        self.delete_all_created_images()

        # Delete the original file
        try:
            self.storage.delete(self.name)
        except Exception:
            pass  # Ignore if file doesn't exist

        self.name = None

        if save:
            self.instance.save()

    def delete_all_created_images(self):
        """Delete all created images even if some are missing"""
        try:
            super().delete_all_created_images()
        except Exception as e:
            logger.warning(f"Error in delete_all_created_images: {e}")
            # If any image is missing, try to delete remaining ones individually
            if hasattr(self, '_create_on_demand'):
                for size_key, sizers in self._create_on_demand.items():
                    for sizer_key, sizer in sizers.items():
                        try:
                            # Get the cached image name
                            cached_image_path = self.get_filtered_root() + sizer.get_filename(self.name)
                            if cached_image_path and default_storage.exists(cached_image_path):
                                default_storage.delete(cached_image_path)
                        except Exception as e:
                            logger.warning(f"Error deleting cached image {size_key}-{sizer_key}: {e}")
                            continue


class SafeVersatileImageField(BaseVersatileImageField):
    attr_class = SafeVersatileImageFieldFile

    def save_form_data(self, instance, data):
        """Handle form data saving with missing files"""
        # Get current field value
        current_file = getattr(instance, self.name)

        # If clearing or updating with new file, delete old files if they exist
        if data is False or (data and data != current_file):
            try:
                if current_file:
                    current_file.delete(save=False)
            except Exception:
                pass  # Ignore errors if files are missing

        super().save_form_data(instance, data)
