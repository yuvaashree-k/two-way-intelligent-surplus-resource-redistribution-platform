from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, Literal


class UserCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8)
    phone: Optional[str] = None

    account_type: Literal["INDIVIDUAL", "NGO"]

    organization_name: Optional[str] = None
    address: Optional[str] = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class ResourceOfferCreate(BaseModel):
    category: str = Field(min_length=2, max_length=50)
    description: Optional[str] = None
    quantity: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    unit: Optional[str] = None
    item_condition: Optional[str] = None
    expiry_date: Optional[datetime] = None
    pickup_location: Optional[str] = None
