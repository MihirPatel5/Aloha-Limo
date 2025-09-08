from ninja import Router
from authentication.services import GoogleAuthService,AuthService
from ninja_jwt.authentication import JWTAuth

auth = JWTAuth()
router = Router()

google_auth_services = GoogleAuthService()


@router.get("/google/authorization",
            summary="Generate authorization url for Login",
            description="This function is generate and return google authorization url for login")
def google_auth_url(request):
    return google_auth_services.get_authorization_url(request)


@router.get("/google/callback",summary="Return access code")
def google_callback_url(request,code):
    return google_auth_services.google_callback(request,code)


@router.post("/google/login",
            summary="Google Login",
            description="Validate access code and logged in after verified user info.")
def google_login(request, code: str):
    return google_auth_services.google_login(request, code)


@router.post("/logout",
            summary="Logout function",
            description="this function logged out user.",auth=auth)
def logout(request, refresh_token: str):
    return AuthService.logout(refresh_token)