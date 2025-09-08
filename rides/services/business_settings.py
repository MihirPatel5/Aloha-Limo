# services/common.py
from enum import Enum
from typing import Any, Type, NamedTuple
from decimal import Decimal


class SettingGroup(Enum):
    BOOKING = "BOOKING"
    PRICING = "PRICING"
    GENERAL = "GENERAL"


class BusinessSetting(NamedTuple):
    key: str
    type_: Type
    default: Any
    group: SettingGroup
    description: str
    cached_value: Any = None


class Setting(Enum):

    BUSINESS_TIMEZONE=BusinessSetting(
        key='BUSINESS_TIMEZONE',
        type_=str,
        # NOTE: chicago time
        default='America/Chicago',
        group=SettingGroup.GENERAL,
        description="Timezone "
    )


    EXTRA_STOP_FEE = BusinessSetting(
        key="EXTRA_STOP_FEE",
        type_=Decimal,
        default=Decimal("15.0"),
        group=SettingGroup.PRICING,
        description="Fixed amount of the fare that is added as extra stops"
    )
    EARLY_LATE_FEE = BusinessSetting(
        key="EARLY_LATE_FEE",
        type_=Decimal,
        default=Decimal("10.0"),
        group=SettingGroup.PRICING,
        description="Fixed amount of the fare that is added as early/late fee"
    )
    EARLY_LATE_START_TIME = BusinessSetting(
        key="EARLY_LATE_START_TIME",
        type_=str,
        default='17:00',
        group=SettingGroup.PRICING,
        description="Time of the day when early/late surcharge starts in 24h format"
    )
    EARLY_LATE_END_TIME = BusinessSetting(
        key="EARLY_LATE_END_TIME",
        type_=str,
        default='02:00',
        group=SettingGroup.PRICING,
        description="Time of the day when early/late surcharge ends in 24h format"
    )
    WEEKEND_SURCHARGE_PERCENTAGE = BusinessSetting(
        key="WEEKEND_SURCHARGE_PERCENTAGE",
        type_=Decimal,
        default=Decimal("20.0"),
        group=SettingGroup.PRICING,
        description="Percentage of the fare that is added as weekend surcharge"
    )
    WEEKEND_START_DAY = BusinessSetting(
        key="WEEKEND_START_DAY",
        type_=str,
        default='Friday',
        group=SettingGroup.PRICING,
        description="Day of the week when weekend surcharge starts"
    )
    WEEKEND_START_TIME = BusinessSetting(
        key="WEEKEND_START_TIME",
        type_=str,
        default='17:00',
        group=SettingGroup.PRICING,
        description="Time of the day when weekend surcharge starts in 24h format"
    )
    WEEKEND_END_DAY = BusinessSetting(
        key="WEEKEND_END_DAY",
        type_=str,
        default='Sunday',
        group=SettingGroup.PRICING,
        description="Day of the week when weekend surcharge ends"
    )
    WEEKEND_END_TIME = BusinessSetting(
        key="WEEKEND_END_TIME",
        type_=str,
        default='02:00',
        group=SettingGroup.PRICING,
        description="Time of the day when weekend surcharge ends in 24h format"
    )
    FUEL_SURCHARGE_PERCENTAGE = BusinessSetting(
        key="FUEL_SURCHARGE_PERCENTAGE",
        type_=Decimal,
        default=Decimal("3.0"),
        group=SettingGroup.PRICING,
        description="Percentage of the fare that is added as fuel surcharge"
    )
    BOOKING_LEAD_TIME = BusinessSetting(
        key="BOOKING_LEAD_TIME",
        type_=Decimal,
        default=2.0,
        group=SettingGroup.BOOKING,
        description="Lead time for booking a ride in hours"
    )
    GRATUITY_PERCENTAGE = BusinessSetting(
        key="GRATUITY_PERCENTAGE",
        type_=Decimal,
        default=Decimal("10.0"),
        group=SettingGroup.PRICING,
        description="Percentage of the fare that is added as gratuity"
    )
    ADMIN_FEE_PERCENTAGE = BusinessSetting(
        key="ADMIN_FEE_PERCENTAGE",
        type_=Decimal,
        default=Decimal("5.0"),
        group=SettingGroup.PRICING,
        description="Percentage of the fare that is added as admin fee"
    )

    @property
    def key(self) -> str:
        return self.value.key

    @property
    def type_(self) -> Type:
        return self.value.type_

    @property
    def default(self) -> Any:
        return self.value.default

    @property
    def group(self) -> SettingGroup:
        return self.value.group

    @property
    def description(self) -> str:
        return self.value.description

    def clear_cache(self) -> None:
        """Clear cache for this setting"""
        self._value_ = self.value._replace(cached_value=None)

    def get(self) -> Any:
        """
        Fetch the setting value from the cache or database.
        Falls back to default value if not found.
        """
        if self.value.cached_value is not None:
            return self.value.cached_value

        try:
            from rides.models import Setting  # Import here to avoid circular import
            setting = Setting.objects.get(key=self.key)
            value = setting.convert_value()
            self._value_ = self.value._replace(cached_value=value)
            return value
        except:
            return self.default
