from ninja import Schema


class DriverRegistration(Schema):
    email:str
    
    password:str
    user_type :str
    license_number :str
    
class VerificationSchema(Schema):
    email:str
    otp:int
    