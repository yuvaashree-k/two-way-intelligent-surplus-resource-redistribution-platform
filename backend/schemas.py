
from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, Literal


# USER REGISTRATION
class UserCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8)
    phone: Optional[str] = None

    account_type: Literal["INDIVIDUAL", "NGO"]

    organization_name: Optional[str] = None
    address: Optional[str] = None


# USER LOGIN
class UserLogin(BaseModel):
    email: EmailStr
    password: str


# RESOURCE OFFER / DONATION
class ResourceOfferCreate(BaseModel):
    resource_name: str = Field(min_length=2, max_length=100)
    category: str = Field(min_length=2, max_length=50)
    description: Optional[str] = None

    quantity: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    unit: Optional[str] = None
    item_condition: Optional[str] = None

    expiry_date: Optional[datetime] = None
    pickup_location: Optional[str] = None

    availability_start: Optional[datetime] = None
    availability_end: Optional[datetime] = None
    preparation_date: Optional[datetime] = None

    storage_condition: Optional[str] = None
    packaging_details: Optional[str] = None
    hygiene_details: Optional[str] = None


# RESOURCE REQUEST
class ResourceRequestCreate(BaseModel):
    resource_name: str = Field(min_length=2, max_length=100)
    category: str = Field(min_length=2, max_length=50)
    description: Optional[str] = None

    quantity: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    unit: Optional[str] = None

    urgency: Literal["LOW", "MEDIUM", "HIGH"] = "MEDIUM"

    required_by: Optional[datetime] = None
    delivery_location: Optional[str] = None


# Member 4 - match and transaction inputs
class MatchResponseInput(BaseModel):
    action: Literal["ACCEPTED", "REJECTED"]

class HandoverUpdateInput(BaseModel):
    handover_location: str
    handover_datetime: datetime
    handover_notes: Optional[str] = None

class DeliveryStatusInput(BaseModel):
    delivery_status: Literal["HANDED_OVER", "DELIVERED", "DELAYED", "CANCELLED"]
    actual_handed_quantity: Optional[Decimal] = None
    reason: Optional[str] = None

class ReceiptConfirmInput(BaseModel):
    is_received_ok: bool
    actual_received_quantity: Optional[Decimal] = None
    receipt_notes: Optional[str] = None
