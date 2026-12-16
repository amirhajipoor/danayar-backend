from pydantic import BaseModel, field_validator
from app.auth.messages import message

class SendOTPRequest(BaseModel):
    phone_number: str

    @field_validator("phone_number")
    @classmethod
    def validate_iran_phones(cls, v):
        phone = v.replace(' ', '').replace('-', '')

        if not phone.isdigit() or len(phone) != 11 or not phone.startswith('09'):
            raise ValueError(message("validation.phone_invalid"))

        return phone


class SendOTPResponse(BaseModel):
    message: str
    request_id: str


class VerifyOTPRequest(BaseModel):
    phone_number: str
    request_id: str
    code: str

    @field_validator("phone_number")
    @classmethod
    def validate_iran_phones(cls, v):
        phone = v.replace(" ", "").replace("-", "")
        if not phone.isdigit() or len(phone) != 11 or not phone.startswith("09"):
            raise ValueError(message("validation.phone_invalid"))
        return phone

    @field_validator("code")
    @classmethod
    def validate_code(cls, v):
        if len(v) != 5 or not v.isdigit():
            raise ValueError(message("validation.otp_invalid"))
        return v


class VerifyOTPResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

