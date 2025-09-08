from ninja import NinjaAPI, Redoc
from ninja.errors import ValidationError
from authentication.api import router as auth_router
from authentication.api import auth
from customer.api import router as customer_router
from driver.api import router as driver_router
from django.http import JsonResponse

# add title as project name in NinjaAPI
api = NinjaAPI(title="Aloha Limos API", docs=Redoc())
api.add_router("notifications",'notifications.api.router',tags=["Notification"])
api.add_router('rides', 'rides.api.router', tags=["Rides"])
api.add_router('auth', auth_router, tags=["Authentication"])
api.add_router('customer', customer_router, tags=["Customer"])
api.add_router('driver', driver_router, tags=['Driver'])

@api.get('/hello',auth=auth)
def hello(request):
    if request.auth is None:
        return JsonResponse({"error": "Token is invalid or expired"}, status=401)
    return "Hello World"


@api.exception_handler(ValidationError)
def validation_error_handler(request, exc):
    return api.create_response(
        request,
        {"detail": str(exc)},
        status=400,
    )
