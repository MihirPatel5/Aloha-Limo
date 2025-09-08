# calculate fare based on car type and miles
from rides.api import LocationInput
from rides.enums import Ride
from rides.models import CarType, CarTypePricing, ZipCode, AirportPickupOption, Airport


def location_match(loc1, loc2):
    return all([
        loc1.latitude == loc2.latitude,
        loc1.longitude == loc2.longitude,
        loc1.zip_code == loc2.zip_code
    ])


class FareBuilder:

    def __init__(self, car_type_id: int):
        self.child_seats = None
        self.ride_details = None
        self.route = None
        self.luggage = None
        self.passengers = None
        self.car_type = None
        self.pricing = None
        self.__init_pricing(car_type_id)

    def __init_pricing(self, car_type_id: int) -> None:
        try:
            car_type = CarType.objects.get(pk=car_type_id)

            if not car_type.status == 'active':
                raise ValueError(f"Car type {car_type_id} is not active")

            pricing: CarTypePricing = CarTypePricing.objects.get(car_type=car_type)

            self.car_type = car_type
            self.pricing = pricing

        except CarType.DoesNotExist:
            raise ValueError(f"Car type {car_type_id} does not exist")
        except CarTypePricing.DoesNotExist:
            raise ValueError(f"Car type {car_type_id} does not have pricing")

    def add_passengers(self, count: int) -> 'FareBuilder':
        if self.car_type.seating_capacity < count:
            raise ValueError(f"Car type {self.car_type.id} does not have {count} seats")

        self.passengers = count
        return self

    def add_luggage(self, count: int) -> 'FareBuilder':
        if self.car_type.luggage_capacity < count:
            raise ValueError(f"Car type {self.car_type.id} does not have {count} luggage")

        self.luggage = count

        return self

    def add_route(self, pickup: LocationInput, drop_off: LocationInput, stops: list[LocationInput]) -> 'FareBuilder':
        # check if pickup zip code is in the zipcode table
        if not ZipCode.objects.filter(zip_code=pickup.zip_code).exists():
            raise ValueError(f"Pickup zip code {pickup.zip_code} is not valid")

        # check if drop off zip code is in the zipcode table
        if not ZipCode.objects.filter(zip_code=drop_off.zip_code).exists():
            raise ValueError(f"Drop off zip code {drop_off.zip_code} is not valid")

        # check if all stops have zip code in the zipcode table
        for stop in stops:
            if not ZipCode.objects.filter(zip_code=stop.zip_code).exists():
                raise ValueError(f"Stop {stop.zip_code} is not valid")

        self.route = {
            'pickup': pickup,
            'drop_off': drop_off,
            'stops': stops
        }

        return self

    def add_ride_details(self, ride_type: str, details: dict) -> 'FareBuilder':
        if ride_type not in Ride.Type:
            raise ValueError(f"Ride type {ride_type} is not valid")

        match ride_type:
            case Ride.Type.FROM_AIRPORT:
                self.__validate_from_airport(details)
            case Ride.Type.TO_AIRPORT:
                self.__validate_to_airport(details)
            case Ride.Type.POINT_TO_POINT:
                pass
            case Ride.Type.HOURLY_CHARTER:
                self.__validate_hourly_charter(details)

        self.ride_details = {
            'ride_type': ride_type,
            'details': details
        }

        return self

    def __validate_from_airport(self, details):
        if 'airport_pickup_option_id' not in details:
            raise ValueError("Airport pickup option id is required")

        # check from airport pickup option if the airport latitude and longitude match with pickup location
        try:
            airport_pickup_option = AirportPickupOption.objects.get(pk=details['airport_pickup_option_id'])
            if airport_pickup_option.status != 'active':
                raise ValueError(f"Airport pickup option {airport_pickup_option.id} is not active")

            airport = airport_pickup_option.airport
            if not location_match(airport, self.route['pickup']):
                raise ValueError(f"Airport pickup option {airport_pickup_option.id} does not match pickup location")

            if airport.status != 'active':
                raise ValueError(f"Airport {airport.id} is not active")

            if airport_pickup_option.pickup_point.status != 'active':
                raise ValueError(f"Airport pickup point {airport_pickup_option.pickup_point.id} is not active")

        except AirportPickupOption.DoesNotExist:
            raise ValueError(f"Airport pickup option {details['airport_pickup_option_id']} does not exist")

    def __validate_to_airport(self, details):
        if 'drop_off_airport_code' not in details:
            raise ValueError("Drop off airport code is required")

        # check to airport pickup option if the airport latitude and longitude match with drop off location
        try:
            airport = Airport.objects.get(code=details['drop_off_airport_code'])
            if airport.status != 'active':
                raise ValueError(f"Airport {airport.id} is not active")

            if not location_match(airport, self.route['drop_off']):
                raise ValueError(f"Airport {airport.id} does not match drop off location")

        except Airport.DoesNotExist:
            raise ValueError(f"Airport {details['drop_off_airport_code']} does not exist")

    def __validate_hourly_charter(self, details):
        if 'booked_hours' not in details:
            raise ValueError("Booked hours is required")

        if details['booked_hours'] < self.car_type.min_hire_hours:
            raise ValueError(f"Booked hours {details['booked_hours']} is less than minimum hire hours {self.car_type.min_hire_hours}")

    def add_child_seats(self, seats) -> 'FareBuilder':
        self.child_seats = seats
        return self

    def calculate_fare(self):
        line_items = []
        total_fare = 0

        # Add base fare
        base_fare = {}
        match self.ride_details.ride_type:
            case Ride.Type.FROM_AIRPORT | Ride.Type.TO_AIRPORT | Ride.Type.POINT_TO_POINT:
                base_fare['name'] = "Rate"

            case Ride.Type.HOURLY_CHARTER:
                base_fare['name'] = "Hourly"
                base_fare['unit_value'] = self.pricing.hourly_rate
                base_fare['calculation_type'] = "fixed_amount"
                base_fare['quantity'] = self.ride_details.details['booked_hours']

            case _:
                raise ValueError(f"Invalid ride type: {self.ride_details.ride_type}")

