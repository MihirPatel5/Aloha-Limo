from datetime import datetime, timezone, time, date, timedelta
import json
import  pytest
import os

from rides.services.business_settings import Setting
from rides.services.settings_initializer import initialize_settings
from django.conf import settings
from django.core.management import call_command


@pytest.fixture
def load_test_data(db):
    """Load fixture data from the project-level 'fixtures' folder."""
    fixture_path = os.path.join(settings.BASE_DIR, "fixtures", "rides_data.json")
    initialize_settings()
    call_command("loaddata", fixture_path)

@pytest.mark.django_db
def test_pickup_datetime(client,load_test_data) :
    url = "http://localhost/api/rides/fare"
    pickup_date = "2025-02-10"
    pickup_time = "13:19"
    lead= Setting.BOOKING_LEAD_TIME.get()
    lead_time =timedelta(hours = lead)
    user_data = {
            "car_type_id":1,
            "pickup_date": pickup_date,
            "pickup_time": pickup_time,
            "passenger_count": 0,
            "luggage_count": 0,

            "pickup_location": {
                "latitude": "41.9786110",
                "longitude": "-87.9047240",
                "full_address": "string",
                "zip_code": "60638"
            },
            "drop_off_location": {
                "latitude": "41.7883000",
                "longitude": "-87.7407000",
                "full_address": "string",
                "zip_code": "60638"
            },

            "ride_type": "to_airport",

            "ride_to_airport": {
                "drop_off_airport_code": "MDW"
            }

    }

    response = client.post(url, json.dumps(user_data), content_type = "application/json")

    local_date = datetime.now()
    local_time = datetime.now()
    assert response.status_code == 200
    assert  date.fromisoformat(pickup_date) >=local_date.date()
