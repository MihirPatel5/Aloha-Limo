from dataclasses import dataclass,field
import requests

from django.conf import settings
from django.template.loader import render_to_string
from ninja.errors import ValidationError


@dataclass
class Email:
    _to : list = field(default_factory = list )
    subject : str | None = None 
    html : str | None = None
    text : str | None = None 
    _cc : list = field(default_factory = list )

    def __init__(self,subject):  
        self.subject = subject
        self._to = []
        self._cc = []


    def to(self, email : str, name: str | None = None):
        recipient = f"{name} <{email}>" if name else email
        self._to.append(recipient)
        return self

    

    def add_template(self, template: str, context: dict | None = None):
        if template and not context :
            raise ValidationError("A 'context' is required when addind an 'html' template")

        self.html = render_to_string(template , context )
        return self

    def add_subject(self, subject: str):
        self.subject = subject
        
        return self

    def validate(self):
        if not self.text and not self.html:
            raise ValidationError("either  a 'text' or a 'template' must be provided ")


        if not self.subject:
            raise ValidationError("expected a 'subject' but got 'None'")



    def cc(self, cc: str):
        if cc:
            self._cc.append(cc)
        return self

    def add_text(self, text: str):
        self.text = text

        return self

    def send(self):

        data = {}

        if not self.text and not self.html :
            raise ValidationError("either an 'html' or 'text' must be provided")


        data["from"] = settings.DEFAULT_EMAIL
        data["to"] = self._to
        data["subject"] = self.subject

        if self.html :
            data['html'] = self.html
        if self.text :
            data['text'] = self.text
        if self._cc :
            data['cc'] = self._cc

        try:
            response = requests.post(
                settings.MAILGUN_URL,
                auth = ("api", settings.MAILGUN_API),
                data = data,
            )

            if response.status_code == 200:
                return response.json()

            else:
                raise ValidationError(f"could not send email , reason {response.text}")

        except Exception as e:
            raise ValidationError(f"Mailgun errr : {str(e)}")
