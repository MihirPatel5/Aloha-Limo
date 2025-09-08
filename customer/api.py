from ninja import Router,Schema
from authentication.services import AuthService
from .schema import CustomerSchema, CustomerVerify

router = Router()
auth_service = AuthService()


@router.post("/auth/request-otp", summary="Customer OTP Login")
def request_otp(request, data:CustomerSchema):
    print('data: ', data)
    return auth_service.request_otp(data.email, user_type="customer")

@router.post("/auth/verify-otp", summary="Verify OTP for Customer")
def verify_otp(request, data:CustomerVerify):
    return auth_service.verify_otp(data.email, data.otp)