from ninja import  Router
from .email import  Email
from .sms import send_text_message
router = Router()

@router.get("/test-email")
def send_email(request):
    email=Email("testing the new class123")
    response = (email
                .add_text("hello there!123")
               .add_template("email.html",{"title":"MY TITLE"})
               .to("bettiryassine@gmail.com" )
                .cc("bettiryassine@gmail.com")
               .send()
               )
    return  response

@router.get("/test-text")
def send_text(request) :

    response = send_text_message(
            number = "+213793359663",
            message = "Hello from Pc"
    )

    return response.body

