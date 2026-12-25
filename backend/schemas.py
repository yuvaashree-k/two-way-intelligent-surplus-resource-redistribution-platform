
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
