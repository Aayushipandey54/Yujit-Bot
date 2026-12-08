from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, EmailStr, Field


class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=120)
    role: Literal["buyer", "seller"] = "buyer"
    company_name: Optional[str] = Field(None, max_length=150)
    phone: Optional[str] = Field(None, max_length=40)
    target_budget: Optional[float] = Field(None, gt=0)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class ProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=120)
    company_name: Optional[str] = Field(None, max_length=150)
    phone: Optional[str] = Field(None, max_length=40)
    bio: Optional[str] = Field(None, max_length=1000)
    target_budget: Optional[float] = Field(None, gt=0)
    default_strategy: Optional[Literal["aggressive", "balanced", "cooperative"]] = None


class UserResponse(BaseModel):
    id: int
    email: EmailStr
    full_name: str
    role: str
    company_name: Optional[str] = None
    phone: Optional[str] = None
    bio: Optional[str] = None
    target_budget: Optional[float] = None
    default_strategy: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
