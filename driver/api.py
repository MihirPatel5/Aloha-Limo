from ninja import Router
from .models import Driver
from core.models import User
from authentication.services import AuthService
from notifications.email import Email
from authentication.utils import generate_and_store_otp,verify_otp
from .schema import DriverRegistration,VerificationSchema

router = Router()
auth_service = AuthService()

    
@router.post("auth/register")
def driver_registration(request, data:DriverRegistration):
    print('data: ', data.email)
    driver_user= auth_service.register_user(email=data.email,password=data.password,user_type=data.user_type)
    if driver_user.get('error') == "Only drivers can register via email & password" or driver_user.get('error') == "Email already registered":
        return driver_user.get('error')
    else:
        Driver.objects.get_or_create(user_id=driver_user.get('user_id'), license_number=data.license_number)
        email = Email(subject="Driver Account Verification")
        email.to(email=data.email, name="Test Driver")
        otp=generate_and_store_otp(data.email)
        email.add_text(
            text=f"this your OTP : {otp}"
        )
        email.send()
        return "Driver registration completed, please check your email and verify OTP"

@router.post("auth/driver-verification")
def driver_verification(request, data:VerificationSchema):
    is_verify = verify_otp(email=data.email, otp=data.otp)
    if is_verify:
        driver_user = User.objects.get(email=data.email)
        driver_user.is_active = True
        driver_user.is_staff=True
        driver_user.save()
        return "Driver has been verified!"
    else:
        return "Driver account hasn't verified, please try again!"
    

@router.post("/auth/login", summary="Driver Login with Password")
def driver_login(request, email: str, password: str):
    return auth_service.login_with_password(email, password, user_type="driver")