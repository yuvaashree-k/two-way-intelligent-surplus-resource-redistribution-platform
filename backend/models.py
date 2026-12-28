
from sqlalchemy import (
    Column, Integer, String, Enum, Text, Boolean, TIMESTAMP,
    ForeignKey, Numeric, DateTime, text
)
from sqlalchemy.sql import func
from database import Base


class User(Base):
    __tablename__ = "users"

    user_id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    phone = Column(String(15), nullable=True)

    account_type = Column(
        Enum("INDIVIDUAL", "NGO", "ADMIN"),
        nullable=False
    )

    organization_name = Column(String(150), nullable=True)
    address = Column(Text, nullable=True)
    is_verified = Column(Boolean, default=False)

    created_at = Column(
        TIMESTAMP,
        server_default=func.current_timestamp()
    )


class ResourceOffer(Base):
    __tablename__ = "resource_offers"

    offer_id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.user_id"), nullable=False)

    resource_name = Column(String(100), nullable=True)
    category = Column(String(50), nullable=False)
    description = Column(Text, nullable=True)

    quantity = Column(Numeric(10, 2), nullable=False)
    unit = Column(String(30), nullable=True)
    item_condition = Column(String(50), nullable=True)
    image_path = Column(String(255), nullable=True)

    ai_verification_status = Column(
        String(30),
        server_default=text("'PENDING'")
    )

    verification_status = Column(
        String(30),
        server_default=text("'PENDING'")
    )

    availability_start = Column(DateTime, nullable=True)
    availability_end = Column(DateTime, nullable=True)
    preparation_date = Column(DateTime, nullable=True)

    storage_condition = Column(String(255), nullable=True)
    packaging_details = Column(Text, nullable=True)
    hygiene_details = Column(Text, nullable=True)

    expiry_date = Column(DateTime, nullable=True)
    pickup_location = Column(Text, nullable=True)

    status = Column(
        String(30),
        server_default=text("'AVAILABLE'")
    )
    
    
    

    created_at = Column(
        TIMESTAMP,
        server_default=func.current_timestamp()
    )


class ResourceRequest(Base):
    __tablename__ = "resource_requests"

    request_id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.user_id"), nullable=False)

    resource_name = Column(String(100), nullable=True)
    category = Column(String(50), nullable=False)
    description = Column(Text, nullable=True)

    quantity = Column(Numeric(10, 2), nullable=False)
    unit = Column(String(30), nullable=True)
    urgency = Column(String(30), nullable=True)

    required_by = Column(DateTime, nullable=True)
    delivery_location = Column(Text, nullable=True)

    status = Column(
        String(30),
        server_default=text("'PENDING'")
    )
    verification_status = Column(
        String(30),
        server_default=text("'PENDING'")
    )

    created_at = Column(
        TIMESTAMP,
        server_default=func.current_timestamp()
    )
class Transaction(Base):
    __tablename__ = "transactions"

    transaction_id = Column(Integer, primary_key=True, autoincrement=True)

    offer_id = Column(
        Integer,
        ForeignKey("resource_offers.offer_id"),
        nullable=False
    )

    request_id = Column(
        Integer,
        ForeignKey("resource_requests.request_id"),
        nullable=False
    )

    matched_quantity = Column(Numeric(10, 2), nullable=False)

    match_status = Column(
        String(30),
        server_default=text("'CONFIRMED'")
    )

    delivery_status = Column(
        String(30),
        server_default=text("'PENDING'")
    )

    created_at = Column(
        TIMESTAMP,
        server_default=func.current_timestamp()
    )