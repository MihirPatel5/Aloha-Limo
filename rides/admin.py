from django.contrib import admin
from versatileimagefield.fields import VersatileImageField

from .models import CarType, ZipCode, Airport, AirportPickupOption, AirportPickupPoint, Setting, ChildSeat, \
    CarTypePricing
from .services.settings_initializer import initialize_settings
from versatileimagefield.widgets import SizedImageCenterpointClickDjangoAdminWidget

from .widgets import LivePreviewSizedImageWidget

admin.site.register(ZipCode, list_display=['zip_code', 'status'], ordering=['zip_code'])
admin.site.register(Airport, list_display=['name', 'code', 'status'])
admin.site.register(AirportPickupPoint, list_display=['name', 'inside', 'instructions', 'status'])
admin.site.register(AirportPickupOption, list_display=['airport', 'pickup_point', 'price', 'status'])
admin.site.register(ChildSeat, list_display=['name', 'price'])


@admin.action(description="Initialize settings")
def initialize_default_settings(model, request, queryset):
    initialize_settings()
    model.message_user(request, "Settings initialized successfully")


@admin.register(Setting)
class SettingAdmin(admin.ModelAdmin):
    list_display = ('key', 'description', 'value', 'type', 'group')
    readonly_fields = ('key', 'description', 'type')  # Make these fields read-only
    list_filter = ('group',)
    ordering = ('group', 'key')
    actions = [initialize_default_settings]

    def has_add_permission(self, request):
        # Prevent adding new settings via the admin
        return False

    def has_delete_permission(self, request, obj=None):
        # Prevent deleting settings via the admin
        return False


class CarTypePricingInline(admin.StackedInline):  # or use TabularInline for a more compact view
    model = CarTypePricing
    extra = 0  # No extra empty forms
    max_num = 1  # Maximum one form
    min_num = 1  # Minimum one form
    can_delete = False  # Cannot delete the pricing
    show_change_link = False  # No need for change link since it's inline
    verbose_name = "Pricing"
    verbose_name_plural = "Pricing"


@admin.register(CarType)
class CarTypeAdmin(admin.ModelAdmin):
    list_display = ['name', 'get_base_price', 'get_miles_rate', 'get_hourly_rate', 'min_hire_hours', 'status']
    inlines = [CarTypePricingInline]

    formfield_overrides = {
        VersatileImageField: {'widget': LivePreviewSizedImageWidget},
    }

    @admin.display(description='Base Price')  # This sets the column header
    def get_base_price(self, obj):
        try:
            return obj.pricing.first().base_price
        except (CarTypePricing.DoesNotExist, AttributeError):
            return '-'

    @admin.display(description='Miles Rate')
    def get_miles_rate(self, obj):
        try:
            return obj.pricing.first().miles_rate
        except (CarTypePricing.DoesNotExist, AttributeError):
            return '-'

    @admin.display(description='Hourly Rate')
    def get_hourly_rate(self, obj):
        try:
            return obj.pricing.first().hourly_rate
        except (CarTypePricing.DoesNotExist, AttributeError):
            return '-'
