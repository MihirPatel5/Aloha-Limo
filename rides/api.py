from datetime import date, time
from typing import List, Optional, Union, Annotated

from django.shortcuts import get_object_or_404
from ninja import Router, ModelSchema, Schema
from ninja.errors import ValidationError
from ninja.orm import create_schema
from pydantic import Field, model_validator, field_validator

from .enums import Ride
from .models import CarType, Airport, AirportPickupOption, AirportPickupPoint, Setting, ChildSeat, CarTypePricing
from .services.fare_calculator import FareBuilder
from .services.location import is_valid_zip_code
from .utils import generate_thumbnail_url

router = Router()

CarTypeModelSchema = create_schema(
    model=CarType,
    exclude=["image_ppoi"],
)


class CarTypePricingSchema(ModelSchema):
    class Config:
        model = CarTypePricing
        model_fields = ['base_price', 'miles_rate', 'hourly_rate']


class CarTypeSchema(CarTypeModelSchema):
    thumbnail: Optional[str] = None
    pricing: Optional[CarTypePricingSchema]  # Include the related pricing schema

    @staticmethod
    def resolve_thumbnail(obj, context):
        return generate_thumbnail_url(obj, context, field_name="image")

    @staticmethod
    def resolve_pricing(obj):
        try:
            return obj.pricing.first()
        except CarTypePricing.DoesNotExist:
            return None


class AirportPickupPointSchema(ModelSchema):
    class Config:
        model = AirportPickupPoint
        model_fields = '__all__'


class AirportPickupOptionSchema(ModelSchema):
    class Config:
        model = AirportPickupOption
        model_fields = '__all__'

    pickup_point: AirportPickupPointSchema


class AirportSchema(ModelSchema):
    class Config:
        model = Airport
        model_fields = '__all__'

    pickup_options: List[AirportPickupOptionSchema] = None

    @staticmethod
    def resolve_pickup_options(airport: Airport):
        return AirportPickupOption.objects.filter(
            airport=airport,
            status='active',
            pickup_point__status='active'
        )


class SettingSchema(ModelSchema):
    class Meta:
        model = Setting
        exclude = ['id']


class ChildSeatSchema(ModelSchema):
    class Config:
        model = ChildSeat
        model_fields = '__all__'

    name: str
    price: float


class Metadata(Schema):
    airports: List[AirportSchema] = None
    fleet: List[CarTypeSchema] = None
    settings: List[SettingSchema] = None
    seats: List[ChildSeatSchema] = None


class SeatInput(Schema):
    name: ChildSeat.SeatType
    count: int


class LocationInput(Schema):
    latitude: float
    longitude: float
    full_address: str
    zip_code: str

    @field_validator('zip_code')
    def validate_zip_code(cls, v):
        if not is_valid_zip_code(v):
            raise ValueError(f"No service Zip code {v}")
        return v


class FromAirportInput(Schema):
    airport_pickup_option_id: int
    airline: str
    flight_number: str
    flight_type: Ride.FromAirport.FlightType
    global_entry: bool


class ToAirportInput(Schema):
    drop_off_airport_code: str = Field(..., description="3-character airport code")


class HourlyCharterInput(Schema):
    booked_hours: float


class FareIn(Schema):
    car_type_id: int
    pickup_date: date
    pickup_time: time
    passenger_count: int
    luggage_count: int
    seats_extra: List[SeatInput] = None
    pickup_location: LocationInput
    drop_off_location: LocationInput
    intermediate_stops: List[LocationInput] = None
    ride_type: Ride.Type
    ride_from_airport: FromAirportInput = Field(None, description="Required if ride_type is 'from_airport'.")
    ride_to_airport: ToAirportInput = Field(None, description="Required if ride_type is 'to_airport'.")
    ride_hourly_charter: HourlyCharterInput = Field(None, description="Required if ride_type is 'hourly_charter'.")

    @model_validator(mode="after")
    def validate_ride_type_details(self):
        errors = []
        if self.ride_type == Ride.Type.FROM_AIRPORT and not self.ride_from_airport:
            errors.append({"loc": ("ride_from_airport",),
                           "msg": "Details must be provided for 'from_airport'."
                           })
        if self.ride_type == Ride.Type.TO_AIRPORT and not self.ride_to_airport:
            errors.append({"loc": ("ride_to_airport",),
                           "msg": "Details must be provided for 'to_airport'."
                           })
        if self.ride_type == Ride.Type.HOURLY_CHARTER and not self.ride_hourly_charter:
            errors.append({"loc": ("ride_hourly_charter",),
                           "msg": "Details must be provided for 'hourly_charter'."
                           })

        if errors:
            # Correctly instantiate ValidationError with a list of errors and the model
            raise ValidationError(errors)
        return self


class SimpleFare(Schema):
    type: str = "simple"
    name: str
    line_total: float


class FixedAmountFare(Schema):
    type: str = "fixed_amount"
    name: str
    line_total: float
    unit_value: float
    quantity: float
    show_details: bool = False


class PercentageFare(Schema):
    type: str = "percentage"
    name: str
    line_total: float
    percentage: float
    show_details: bool = False


class FareOut(Schema):
    total_fare: float
    breakdown: List[Union[PercentageFare, FixedAmountFare, SimpleFare]]


@router.get(
    '/metadata',
    response=Metadata,
    description="""
    - fleet_thumbsize: Optionally specify a thumbnail size in the form 'WIDTHxHEIGHT'.
    - `WIDTH` and `HEIGHT` must be integers.
    """
)
def get_metadata(
    request,
    fleet_thumbsize: Annotated[
        Optional[str],
        Field(pattern=r"^\d+x\d+$", description="Thumbnail size in the form 'WIDTHxHEIGHT'")
    ] = None
):
    return {
        'airports': get_airports(request),
        'fleet': get_fleet(request, thumbsize=fleet_thumbsize),
        'settings': Setting.objects.all(),
        'seats': get_seats(request)
    }


@router.get('/airports', response=List[AirportSchema])
def get_airports(request):
    return Airport.active.all()  # type: ignore[attr-defined]


@router.get(
    "/fleet",
    response=List[CarTypeSchema],
    summary="Get active CarTypes",
    description="""
    - thumbsize: Optionally specify a thumbnail size in the form 'WIDTHxHEIGHT'. 
    - `WIDTH` and `HEIGHT` must be integers.
    """
)
def get_fleet(
    request,
    thumbsize: Annotated[
        Optional[str],
        Field(pattern=r"^\d+x\d+$", description="Thumbnail size in the form 'WIDTHxHEIGHT'")
    ] = None
):
    width = None
    height = None

    if thumbsize:
        width_str, height_str = thumbsize.split("x")
        width = int(width_str)
        height = int(height_str)

    request.width = width
    request.height = height
    return CarType.objects.filter(
        pricing__isnull=False,  # Has pricing
        status='active'  # Is active
    )


@router.get('/seats', response=List[ChildSeatSchema])
def get_seats(request):
    return ChildSeat.objects.all()


@router.post('/fare', response=FareOut)
def create_fare(request, payload: FareIn):
    car_type = get_object_or_404(
        CarType.objects.filter(pricing__isnull=False, status="active"),
        id=payload.car_type_id
    )
    fare_builder = (FareBuilder(
        car_type=car_type,
        calculation_type='by_hours' if payload.ride_type == Ride.Type.HOURLY_CHARTER else 'by_distance'
    ).add_pickup_date_time(payload.pickup_date, payload.pickup_time))

    if payload.ride_type == Ride.Type.HOURLY_CHARTER:
        fare_builder.add_hours(payload.ride_hourly_charter.booked_hours)
    else:
        fare_builder.add_route(
            pickup=payload.pickup_location,
            drop_off=payload.drop_off_location,
            stops=payload.intermediate_stops
        )

    if payload.ride_type == Ride.Type.FROM_AIRPORT:
        pickup_option = AirportPickupOption.objects.get(pk=payload.ride_from_airport.airport_pickup_option_id)
        fare_builder.add_airport_pickup(pickup_option)

    if payload.seats_extra:
        fare_builder.add_child_seats(payload.seats_extra)

    total, breakdown = fare_builder.calculate_fare()
    return {
        'total_fare': total,
        'breakdown': breakdown
    }

