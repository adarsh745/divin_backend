from typing import Optional
from pydantic import BaseModel, EmailStr

class UserBase(BaseModel):
    email: Optional[EmailStr] = None
    full_name: str
    mobile_number: str
    city: Optional[str] = None
    district: Optional[str] = None
    state: Optional[str] = None
    programme_centre: Optional[str] = None
    occasion: Optional[str] = None
    coupons_purchased: Optional[int] = 0
    role: Optional[str] = "user"

    # New Field
    referred_by_code: str | None = None
    
class UserCreate(UserBase):
    password: Optional[str] = None

class UserResponse(UserBase):
    id: int
    is_active: bool
    referral_code: Optional[str] = None
    reward_points: Optional[int] = 0

    class Config:
        from_attributes = True

class UserLogin(BaseModel):
    email: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str
    token: str
    user: UserResponse

class TokenData(BaseModel):
    email: Optional[str] = None
