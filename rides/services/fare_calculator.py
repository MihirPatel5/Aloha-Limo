from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import timedelta, time, date, datetime, timezone
from decimal import Decimal
from math import sin, sqrt, radians, asin, cos
from typing import Literal, List, Union
from zoneinfo import ZoneInfo

from ninja.errors import ValidationError

from rides.models import CarType, CarTypePricing, AirportPickupOption, ChildSeat
from rides.services.business_settings import Setting
from rides.services.weekend import check_weekend, check_night_time


class FareBuilder:

    def __init__(self, car_type: CarType, calculation_type: Literal['by_distance', 'by_hours']):
        self.calculation_type = calculation_type
        self.car_type = car_type
        self.pricing = CarTypePricing.objects.get(car_type=car_type)
        self.fare = Fare()

    def add_route(self, pickup, drop_off, stops=None):
        if self.calculation_type != 'by_distance':
            raise ValueError("Route can only be added for distance-based calculations")

        if stops is None:
            stops = []

        # Combine the route sequence: pickup -> stops -> drop_off
        route = [pickup] + stops + [drop_off]

        # Calculate total distance
        total_distance = 0.0
        for i in range(len(route) - 1):
            total_distance += haversine(
                route[i].latitude, route[i].longitude,
                route[i + 1].latitude, route[i + 1].longitude
            )

        base_rate = self.pricing.base_price + self.pricing.miles_rate * Decimal(total_distance)

        self.fare.base_fare.update(
            enabled=True,
            line_total=float(round(base_rate, 0))
        )

        if len(stops):
            self.fare.extra_stops.update(
                enabled=True,
                quantity=len(stops)
            )

        return self

    def add_hours(self, hours):
        if self.calculation_type != 'by_hours':
            raise ValueError("Hours can only be added for hourly-based calculations")

        self.fare.hourly_fare.update(
            enabled=True,
            quantity=hours,
            unit_value=self.pricing.hourly_rate
        )
        return self

    def add_child_seats(self, seats) -> 'FareBuilder':
        for seat in seats:
            match seat.name:
                case ChildSeat.SeatType.FORWARD_FACING:
                    self.fare.forward_facing_car_seat.update(
                        enabled=True,
                        quantity=seat.count,
                        unit_value=ChildSeat.objects.get(name=seat.name).price
                    )

                case ChildSeat.SeatType.REAR_FACING:
                    self.fare.rear_facing_car_seat.update(
                        enabled=True,
                        quantity=seat.count,
                        unit_value=ChildSeat.objects.get(name=seat.name).price
                    )

                case ChildSeat.SeatType.BOOSTER:
                    self.fare.booster_car_seat.update(
                        enabled=True,
                        quantity=seat.count,
                        unit_value=ChildSeat.objects.get(name=seat.name).price
                    )

                case _:
                    raise ValueError(f"Invalid seat type: {seat.name}")

        return self

    def add_airport_pickup(self, airport_pickup_option: AirportPickupOption):
        pickup_price = airport_pickup_option.price
        if pickup_price > 0.0:
            self.fare.meet_and_greet.update(
                enabled=True,
                unit_value=pickup_price
            )
        return self

    def add_pickup_date_time(self, pickup_date, pickup_time):
        if not is_valid_booking_datetime(pickup_time,pickup_date):
            raise ValidationError("Invalid pickup datetime")

        if check_weekend(pickup_date, pickup_time):
            self.fare.weekend_surcharge.update(enabled=True)
        elif check_night_time(pickup_time):
            self.fare.early_late_fee.update(enabled=True)
        return self

    def calculate_fare(self):
        total_fare = 0.0
        enabled_components = []

        # Dynamically iterate over all FareComponent attributes of the fare object
        for component_name in vars(self.fare):
            component = getattr(self.fare, component_name)
            if isinstance(component, FareComponent) and component.enabled:
                line_total = component.calculate_line_total()

                if line_total > 0:
                    total_fare += line_total
                    enabled_components.append(component)

        return round(total_fare, 2), enabled_components


@dataclass
class FareComponent:
    name: str
    show_details: bool = False
    enabled: bool = False
    line_total: float = 0.0

    def calculate_line_total(self) -> float:
        return self.line_total

    def update(self, **kwargs):
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
        return self


@dataclass
class FixedAmountFareComponent(FareComponent):
    unit_value: float = 0
    quantity: float = 1.0

    def calculate_line_total(self):
        self.line_total = round(float(self.unit_value) * self.quantity, 2)
        return self.line_total


@dataclass
class PercentageFareComponent(FareComponent):
    percentage: float = 0
    dependencies: List[FareComponent] = field(default_factory=list)

    def calculate_line_total(self):
        self.line_total = round(self.percentage * sum(dep.line_total for dep in self.dependencies) / 100.0, 2)
        return self.line_total


@dataclass
class Fare:
    base_fare: FareComponent = field(init=False)
    hourly_fare: FixedAmountFareComponent = field(init=False)
    meet_and_greet: FareComponent = field(init=False)
    gratuity: PercentageFareComponent = field(init=False)
    weekend_surcharge: PercentageFareComponent = field(init=False)
    early_late_fee: FixedAmountFareComponent = field(init=False)
    extra_stops: FixedAmountFareComponent = field(init=False)
    forward_facing_car_seat: FixedAmountFareComponent = field(init=False)
    rear_facing_car_seat: FixedAmountFareComponent = field(init=False)
    booster_car_seat: FixedAmountFareComponent = field(init=False)
    fuel_surcharge: PercentageFareComponent = field(init=False)
    admin_fee: PercentageFareComponent = field(init=False)

    def __post_init__(self):
        self.base_fare = FareComponent(name="Base Rate")
        self.hourly_fare = FixedAmountFareComponent(
            name="Hourly",
            show_details=True
        )
        self.meet_and_greet = FareComponent(
            name="Greet and Meet",
            show_details=False
        )
        self.gratuity = PercentageFareComponent(
            name="Gratuity%",
            percentage=Setting.GRATUITY_PERCENTAGE.get(),
            show_details=True,
            enabled=True,
            dependencies=[self.hourly_fare, self.base_fare, self.meet_and_greet]
        )
        self.weekend_surcharge = PercentageFareComponent(
            name="Weekend Surcharge",
            percentage=Setting.WEEKEND_SURCHARGE_PERCENTAGE.get(),
            dependencies=[self.hourly_fare, self.base_fare],
            show_details=False
        )
        self.early_late_fee = FixedAmountFareComponent(
            name="Early/Late Fee",
            unit_value=Setting.EARLY_LATE_FEE.get(),
            show_details=False
        )
        self.extra_stops = FixedAmountFareComponent(
            name="Extra Stops",
            unit_value=Setting.EXTRA_STOP_FEE.get(),
            show_details=True
        )
        self.forward_facing_car_seat = FixedAmountFareComponent(
            name="Forward Car Seat",
            show_details=True
        )
        self.rear_facing_car_seat = FixedAmountFareComponent(
            name="Rear Car Seat",
            show_details=True
        )
        self.booster_car_seat = FixedAmountFareComponent(
            name="Booster Car Seat",
            show_details=True
        )
        self.fuel_surcharge = PercentageFareComponent(
            name="Fuel Surcharge%",
            percentage=Setting.FUEL_SURCHARGE_PERCENTAGE.get(),
            show_details=False,
            enabled=True,
            dependencies=[self.hourly_fare, self.base_fare]
        )
        self.admin_fee = PercentageFareComponent(
            name="Admin Fee%",
            percentage=Setting.ADMIN_FEE_PERCENTAGE.get(),
            show_details=False,
            enabled=True,
            dependencies=[self.hourly_fare, self.base_fare]
        )


def haversine(lat1: float, lon1: float, lat2: float, lon2: float, unit: Literal["km", "mi"] = "mi"):
    """Calculate the great-circle distance between two points on the Earth."""
    r = 6371.0 if unit == "km" else 3958.8  # Radius in kilometers or miles
    map_scale = 1.4

    # Convert latitude and longitude from degrees to radians
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])

    # Haversine formula
    dlat: float = lat2 - lat1
    dlon: float = lon2 - lon1
    a: float = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    c: float = 2 * asin(sqrt(a))
    distance = r * c * map_scale
    return distance



def is_valid_booking_datetime(
        pickup_time: Union[time, str], pickup_date: Union[date, str]
) -> bool:

    lead_time = timedelta(hours=Setting.BOOKING_LEAD_TIME.get())

    setting_timezone = Setting.BUSINESS_TIMEZONE.get()

    if isinstance(pickup_time, str):
        pickup_time = time.fromisoformat(pickup_time)

    if isinstance(pickup_date, str):
        pickup_date = date.fromisoformat(pickup_date)

    booking_datetime = datetime.combine(
        pickup_date, pickup_time, tzinfo=ZoneInfo(setting_timezone)
    )

    threshold_datetime = datetime.now().astimezone(timezone.utc) + lead_time


    return threshold_datetime <= booking_datetime

