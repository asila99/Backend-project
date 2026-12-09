from pydantic import BaseModel, EmailStr, Field


class GetOtpRequest(BaseModel):
    email: EmailStr


class ValidateOtpRequest(BaseModel):
    email: EmailStr
    otp: str = Field(pattern=r"^\d{6}$")


class MessageResponse(BaseModel):
    detail: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
