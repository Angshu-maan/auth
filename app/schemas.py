from pydantic import BaseModel, Field, validator
from datetime import datetime
from typing import Optional, List

class OTPRequest(BaseModel):
    phone: str = Field(..., min_length=10, max_length=15)
    
    @validator('phone')
    def validate_phone(cls, v):
        if not v.replace('+', '').replace('-', '').replace(' ', '').isdigit():
            raise ValueError('Phone number must contain only digits, +, - and spaces')
        return v

class OTPResponse(BaseModel):
    success: bool
    message: str
    client_id: str  # Client ID to be stored in client memory

class OTPVerify(BaseModel):
    client_id: str
    otp_code: str = Field(..., min_length=6, max_length=6)
    phone: str
    device_name: Optional[str] = "Unknown Device"
    device_type: Optional[str] = "web"

class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    client_id: str

class RenewTokenRequest(BaseModel):
    client_id: str
    fingerprint: str  

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int

class DeviceInfo(BaseModel):
    device_id: str
    device_name: str
    device_type: str
    browser: str
    os: str
    fingerprint_hash: str
    last_active: datetime
    is_active: bool

class UserResponse(BaseModel):
    id: int
    phone: str
    is_active: bool
    is_verified: bool
    created_at: datetime
    devices: List[DeviceInfo] = []





# class UserResponse(BaseModel):
#     id:int
#     phone:str
#     is_active:bool
#     is_verified:bool
#     created_at: datetime\

class APIResponse(BaseModel):
    success: bool
    message: str
    data: Optional[dict] = None