from enum import Enum


class Ride:
    class Type(str, Enum):
        FROM_AIRPORT = "from_airport"
        TO_AIRPORT = "to_airport"
        POINT_TO_POINT = "point_to_point"
        HOURLY_CHARTER = "hourly_charter"

    class FromAirport:
        class FlightType(str, Enum):
            DOMESTIC = "domestic"
            INTERNATIONAL = "international"
