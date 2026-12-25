
from sqlalchemy import Column, Integer, String, Enum, Text, Boolean, TIMESTAMP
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
    created_at = Column(TIMESTAMP, server_default=func.current_timestamp())
