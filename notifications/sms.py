from twilio.rest import Client
from django.conf import settings

account_sid = settings.TWILIO_ACCOUNT_SID
auth_token = settings.TWILIO_AUTH_TOKEN
twilio_from_number = settings.TWILIO_NUMBER


def send_text_message(number : str , message : str) :
    client = Client(account_sid , auth_token )
    response = client.messages.create(
        body = message,
        from_ = twilio_from_number,
        to = number
    )
    return response


