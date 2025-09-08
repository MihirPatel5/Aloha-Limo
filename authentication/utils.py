import random, requests
from ninja_jwt.tokens import RefreshToken
from django.core.cache import cache
from django.conf import settings
from ninja_jwt.settings import api_settings
from ninja_jwt.exceptions import TokenError
from ninja_jwt.authentication import JWTAuth


def generate_and_store_otp(email):
    "delete old OTP from cache if exist and set new otp in cache."
    otp = str(random.randint(100000, 999999))
    cache_key = f"{email}_otp"
    cache.set(cache_key, otp, timeout=300)
    return otp

def verify_otp(email, otp):
    cache_key = f"{email}_otp"
    stored_otp = int(cache.get(cache_key))
    if stored_otp == otp:
        cache.delete(cache_key)
        return True
    return False

def send_otp_email(email, otp):
    """Sends OTP email using Mailgun."""
    subject = "Your OTP Code"
    message = f"Your OTP for login is: {otp}. It is valid for 5 minutes."
    
    response = requests.post(
        settings.MAILGUN_URL,
        auth=("api", settings.MAILGUN_API),
        data={
            "from": settings.DEFAULT_EMAIL,
            "to": email,
            "subject": subject,
            "text": message,
        }
    )
    if response.status_code == 200:
        print("OTP email sent successfully!")
    else:
        print(f"Failed to send email: {response.text}")

def create_jwt_for_user(user):
    try:
        refresh = RefreshToken.for_user(user)
        return {
            "access_token": str(refresh.access_token),
            "refresh_token": str(refresh)
        }
    except TokenError as e:
        return{"error":str(e)}

def decode_jwt(token: str):
    try:
        decoded_token = api_settings.JWT_DECODE_HANDLER(token)
        return decoded_token
    except TokenError as e:
        return {"error": str(e)}

class RevokableJWTAuth(JWTAuth):
    def authenticate(self, request):
        # Authenticate the user and get the token
        user_token = super().authenticate(request)
        if not user_token:
            return None

        user, token = user_token
        payload = Token(token).payload
        jti = payload["jti"]

        # Check if the token is blacklisted
        if cache.get(f"jwt_blacklist:{jti}"):
            raise PermissionDenied("Token has been revoked")

        return user, token