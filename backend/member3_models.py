from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, TIMESTAMP, text
from sqlalchemy.sql import func
from database import Base


class OrganizationVerification(Base):
    __tablename__ = "organization_verification"

    verification_id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.user_id"), nullable=False, unique=True)
    organization_name = Column(String(150), nullable=False)
    registration_number = Column(String(100), nullable=True)
    document_path = Column(String(500), nullable=False)
    verification_status = Column(String(30), nullable=False, server_default=text("'PENDING'"))
    rejection_reason = Column(Text, nullable=True)
    submitted_at = Column(TIMESTAMP, server_default=func.current_timestamp())
    reviewed_by = Column(Integer, ForeignKey("users.user_id"), nullable=True)
    reviewed_at = Column(DateTime, nullable=True)


class Complaint(Base):
    __tablename__ = "complaints"

    complaint_id = Column(Integer, primary_key=True, autoincrement=True)
    complainant_id = Column(Integer, ForeignKey("users.user_id"), nullable=False)
    against_user_id = Column(Integer, ForeignKey("users.user_id"), nullable=True)
    offer_id = Column(Integer, ForeignKey("resource_offers.offer_id"), nullable=True)
    transaction_id = Column(Integer, ForeignKey("transactions.transaction_id"), nullable=True)
    subject = Column(String(150), nullable=False)
    description = Column(Text, nullable=False)
    status = Column(String(30), nullable=False, server_default=text("'OPEN'"))
    admin_notes = Column(Text, nullable=True)
    resolved_by = Column(Integer, ForeignKey("users.user_id"), nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    created_at = Column(TIMESTAMP, server_default=func.current_timestamp())
    updated_at = Column(TIMESTAMP, server_default=func.current_timestamp(), onupdate=func.current_timestamp())
