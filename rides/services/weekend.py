from datetime import datetime, time
from typing import Union
from dataclasses import dataclass


@dataclass
class WeekendDefinition:
    start_day: int  # 0 = Monday, 6 = Sunday
    start_time: time
    end_day: int
    end_time: time

    @classmethod
    def from_strings(cls, start_day: str, start_time: str, end_day: str, end_time: str) -> 'WeekendDefinition':
        """Create WeekendDefinition from string inputs"""
        day_mapping = {
            'monday': 0, 'tuesday': 1, 'wednesday': 2, 'thursday': 3,
            'friday': 4, 'saturday': 5, 'sunday': 6
        }

        start_day_num = day_mapping[start_day.lower()]
        end_day_num = day_mapping[end_day.lower()]

        start_time_obj = datetime.strptime(start_time, '%H:%M').time()
        end_time_obj = datetime.strptime(end_time, '%H:%M').time()

        return cls(start_day_num, start_time_obj, end_day_num, end_time_obj)


def check_weekend(
        date: Union[datetime, str],
        check_time: Union[time, str],
        weekend_def: WeekendDefinition = None
) -> bool:
    """
    Check if given date and time falls within the defined weekend period.

    Args:
        date (Union[datetime, str]): Date (datetime object or 'YYYY-MM-DD' string)
        check_time (Union[time, str]): Time (time object or 'HH:MM' string)
        weekend_def (WeekendDefinition, optional): Custom weekend definition.
            If None, defaults will be retrieved from your Settings.

    Returns:
        bool: True if it's within the weekend, False otherwise.
    """

    # 1. Convert date string to datetime if needed
    if isinstance(date, str):
        date = datetime.strptime(date, '%Y-%m-%d')

    # 2. Convert time string to time object if needed
    if isinstance(check_time, str):
        check_time = datetime.strptime(check_time, '%H:%M').time()

    # 3. Retrieve weekend definition if none is provided
    if weekend_def is None:
        from rides.services.business_settings import Setting
        weekend_def = WeekendDefinition.from_strings(
            start_day=Setting.WEEKEND_START_DAY.get(),
            start_time=Setting.WEEKEND_START_TIME.get(),
            end_day=Setting.WEEKEND_END_DAY.get(),
            end_time=Setting.WEEKEND_END_TIME.get()
        )

    # 4. Convert user date/time and weekend start/end to "minutes since Monday 00:00"
    def to_minutes_since_monday(day: int, t: time) -> int:
        return day * 1440 + t.hour * 60 + t.minute

    day_of_week = date.weekday()  # Monday=0, Tuesday=1, ... Sunday=6

    user_val = to_minutes_since_monday(day_of_week, check_time)
    start_val = to_minutes_since_monday(weekend_def.start_day, weekend_def.start_time)
    end_val = to_minutes_since_monday(weekend_def.end_day, weekend_def.end_time)

    # 5. Check range:
    #    If end_val >= start_val: weekend is within the same week boundary
    #    If end_val <  start_val: weekend crosses the week boundary (e.g., starts Sat 20:00, ends Mon 06:00)

    if end_val >= start_val:
        return start_val <= user_val <= end_val
    else:
        # Crosses boundary: weekend is from start_val up to Sunday midnight AND
        # from Monday midnight up to end_val
        return user_val >= start_val or user_val <= end_val


def check_night_time(
    check_time: Union[time, str],
    night_start_time: Union[time, str] = None,
    night_end_time: Union[time, str] = None
) -> bool:
    """
    Check if a given time falls within the night period.

    Args:
        check_time (Union[time, str]): The time to check (time object or 'HH:MM' string).
        night_start_time (Union[time, str], optional): The start of the night period.
        night_end_time (Union[time, str], optional): The end of the night period.

    Returns:
        bool: True if the time is within the night period, False otherwise.
    """
    # Convert string times to time objects if necessary
    if isinstance(check_time, str):
        check_time = time.fromisoformat(check_time)  # 'HH:MM' -> time object
    if isinstance(night_start_time, str):
        night_start_time = time.fromisoformat(night_start_time)
    if isinstance(night_end_time, str):
        night_end_time = time.fromisoformat(night_end_time)

    # Get default values from Setting if not provided
    if night_start_time is None or night_end_time is None:
        from rides.services.business_settings import Setting
        if night_start_time is None:
            night_start_time = time.fromisoformat(Setting.EARLY_LATE_START_TIME.get())
        if night_end_time is None:
            night_end_time = time.fromisoformat(Setting.EARLY_LATE_END_TIME.get())

    # Compare times, considering the case where night spans midnight
    if night_start_time <= night_end_time:
        # Night is within the same day
        return night_start_time <= check_time <= night_end_time
    else:
        # Night spans midnight
        return check_time >= night_start_time or check_time <= night_end_time
