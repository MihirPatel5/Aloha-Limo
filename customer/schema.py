from typing import Optional
from ninja import Schema

class CustomerSchema(Schema):
    email:str
    user_type: Optional[str] = None

class CustomerVerify(Schema):
    email: str
    otp :int   