from pydantic import BaseModel, Field, validator
from datetime import datetime
from typing import Optional, List

class OTPRequest(BaseModel):
    phone: str = Field(..., min_length=10, max_length=15)
    purpose: str = "login"
    
    @validator('phone')
    def validate_phone(cls, v):
        # Basic phone validation
        if not v.replace('+', '').replace('-', '').replace(' ', '').isdigit():
            raise ValueError('Phone number must contain only digits, +, - and spaces')
        return v

class OTPVerify(BaseModel):
    otp_code: str = Field(..., min_length=6, max_length=6)
    phone: str
    device_name: Optional[str] = "Unknown Device"
    device_type: Optional[str] = "web"

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int

class RefreshTokenRequest(BaseModel):
    refresh_token: str

class DeviceInfo(BaseModel):
    device_id: str
    device_name: str
    device_type: str
    browser: str
    os: str
    last_active: datetime
    is_active: bool

class UserResponse(BaseModel):
    id: int
    phone: str
    is_active: bool
    is_verified: bool
    created_at: datetime
    devices: List[DeviceInfo] = []

class LogoutAllRequest(BaseModel):
    device_id: Optional[str] = None

class APIResponse(BaseModel):
    success: bool
    message: str
    data: Optional[dict] = None