from django.core.cache import cache
from django.conf import settings
from django.core.exceptions import ObjectDoesNotExist
from django.contrib.auth.hashers import make_password
from django.contrib.auth.hashers import check_password
from core.models import User,SocialAccount
from authentication.utils import generate_and_store_otp, verify_otp, create_jwt_for_user
import requests
from authentication.utils import decode_jwt
import google_auth_oauthlib.flow
from notifications.email import Email

GOOGLE_CALLBACK_URL="http://127.0.0.1:8000/api/auth/google/callback"
GOOGLE_USER_INFO="https://www.googleapis.com/oauth2/v1/userinfo"
GOOGLE_TOKEN_URL="https://oauth2.googleapis.com/token"
GOOGLE_AUTH_URL="https://accounts.google.com/o/oauth2/auth"
GOOGLE_PROJECT_ID="youtube-search-378006"

TEMP_CODE_PREFIX = "google_temp_code:"

class GoogleAuthService:
    def __init__(self):
        self.client_id = settings.SOCIALACCOUNT_PROVIDERS['google']['APP']['client_id']
        self.client_secret = settings.SOCIALACCOUNT_PROVIDERS['google']['APP']['secret']

    def get_authorization_url(self, request):
        """Return Google Login URL"""
        redirect_uri = request.build_absolute_uri(GOOGLE_CALLBACK_URL)
        scopes = [
            'https://www.googleapis.com/auth/userinfo.email',
            'https://www.googleapis.com/auth/userinfo.profile',
            'openid',
        ]
        flow = google_auth_oauthlib.flow.Flow.from_client_config(
            {
                "web": {
                    "client_id": self.client_id,
                    "project_id": GOOGLE_PROJECT_ID,
                    "auth_uri": GOOGLE_AUTH_URL,
                    "token_uri": GOOGLE_TOKEN_URL,
                    "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
                    "client_secret": self.client_secret,
                    "redirect_uris": [GOOGLE_CALLBACK_URL],
                }
            },
            scopes=scopes,
        )
        flow.redirect_uri = redirect_uri
        authorization_url, state = flow.authorization_url(
            access_type='offline',
            include_granted_scopes='true',
            login_hint='hint@gmail.com',
            prompt='consent'
        )
        return {"authorization_url": authorization_url, "state": state}

    def google_callback(self, request,code):
        return {
        "code":code
        }
    
    def google_login(self, request, code):
        redirect_uri = request.build_absolute_uri(GOOGLE_CALLBACK_URL)
        data = {
            "code": code,
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
        }
        google_response = requests.post(GOOGLE_TOKEN_URL, data=data)
        if google_response.status_code != 200:
            return {"error": "Failed to retrieve access token from Google"}
        
        access_token = google_response.json().get("access_token")
        if not access_token:
            return {"error": "Google authentication failed"}
        
        user_info_response = requests.get(GOOGLE_USER_INFO, headers={"Authorization": f"Bearer {access_token}"})
        if user_info_response.status_code != 200:
            return {"error": "Failed to retrieve user information from Google"}
        
        user_info = user_info_response.json()
        email = user_info.get("email")
        if not email:
            return {"error": "Email not found in Google response"}
        
        # Get or create user
        user, created = User.objects.get_or_create(
            email=email,
            defaults={
                "username": email.split('@')[0],
                "first_name": user_info.get("given_name", ""),
                "last_name": user_info.get("family_name", "")
            }
        )

        social_account, _ = SocialAccount.objects.get_or_create(
            user=user,
            provider="google",
            uid=user_info.get("id"),
            defaults={"extra_data": user_info}
        )
        social_account.extra_data = user_info
        social_account.save()       
        token = create_jwt_for_user(user)
        
        return {
            "message": "Google login successful",
            "token": token,
            "user_info": {"email": user.email, "first_name": user.first_name, "last_name": user.last_name},
        }


class AuthService:
    def __init__(self):
        self.cache = cache

    def request_otp(self, email, user_type):
        """Handles OTP-based login for users (customers & drivers)."""
        user, created = User.objects.get_or_create(email=email, defaults={"user_type": user_type})
        otp = generate_and_store_otp(email)
        email_to_user = Email(subject="Customer Verification")
        email_to_user.to(email=email, name=user.email)
        otp=generate_and_store_otp(email)
        email_to_user.add_text(
            text=f"this your OTP : {otp}"
        )
        email_to_user.send()
        return {"message": "OTP sent successfully!"}

    def verify_otp(self, email, otp):
        """Verifies OTP and returns JWT if valid."""
        if verify_otp(email, otp):
            user = User.objects.get(email=email)
            token = create_jwt_for_user(user)
            return {"message": "Login successful", "token": token}
        return {"error": "Invalid OTP"}

    def register_user(self, email, password, user_type):
        """Registers a new driver with email and password."""
        if user_type != "driver":
            return {"error": "Only drivers can register via email & password"}

        if User.objects.filter(email=email).exists():
            return {"error": "Email already registered"}

        user = User.objects.create(email=email, password=make_password(password), user_type=user_type,is_active=False)
        return {"message": "Registration successful", "user_id": user.id}

    def login_with_password(self, email, password, user_type):
        """Handles authentication using password for Users."""
        try:
            user = User.objects.get(email=email)
            if user.user_type != user_type:
                return {"error": "Invalid credentials"}
            if not check_password(password, user.password):
                return {"error": "Incorrect password"}
            token = create_jwt_for_user(user)
            return {"message": "Login successful", "token": token}
        except ObjectDoesNotExist:
            return {"error": "User not found"}

    def logout(self, refresh_token):
        """Handles user logout by blacklisting the refresh token."""
        payload = decode_jwt(refresh_token)
        jti = payload.get("jti")
        if not jti:
            return {"error": "Invalid token"}
        expiration = payload.get("exp") - payload.get("iat")
        self.cache.set(f"blacklisted_{jti}", True, timeout=expiration)
        return {"message": "Logout successful"}