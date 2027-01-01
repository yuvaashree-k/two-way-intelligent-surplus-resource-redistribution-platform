from datetime import datetime
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session

from database import get_db
from auth import get_current_user
from models import User, ResourceOffer, ResourceRequest, Transaction, Match
from member3_models import OrganizationVerification, Complaint

router = APIRouter(tags=["Member 3 - Verification & Administration"])

UPLOAD_DIR = Path("uploads/organization_documents")
ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg"}
MAX_DOCUMENT_SIZE = 8 * 1024 * 1024


def require_admin(user: User):
    if user.account_type != "ADMIN":
        raise HTTPException(status_code=403, detail="Admin access required")


@router.post("/organization-verification")
def submit_organization_verification(
    organization_name: str = Form(...),
    registration_number: str = Form(None),
    document: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.account_type != "NGO":
        raise HTTPException(status_code=403, detail="Only NGO accounts can submit organization verification")

    ext = Path(document.filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Upload a PDF, PNG, JPG or JPEG document")

    content = document.file.read(MAX_DOCUMENT_SIZE + 1)
    if len(content) > MAX_DOCUMENT_SIZE:
        raise HTTPException(status_code=413, detail="Document must be 8 MB or smaller")
    if not content:
        raise HTTPException(status_code=400, detail="The uploaded document is empty")

    record = db.query(OrganizationVerification).filter(
        OrganizationVerification.user_id == current_user.user_id
    ).first()

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    filename = f"ngo_{current_user.user_id}_{uuid4().hex}{ext}"
    target = UPLOAD_DIR / filename
    target.write_bytes(content)

    if record:
        old_path = record.document_path
        record.organization_name = organization_name.strip()
        record.registration_number = registration_number
        record.document_path = str(target)
        record.verification_status = "PENDING"
        record.rejection_reason = None
        record.reviewed_by = None
        record.reviewed_at = None
    else:
        record = OrganizationVerification(
            user_id=current_user.user_id,
            organization_name=organization_name.strip(),
            registration_number=registration_number,
            document_path=str(target),
            verification_status="PENDING",
        )
        db.add(record)

    current_user.organization_name = organization_name.strip()
    current_user.is_verified = False
    db.commit()
    db.refresh(record)
    return {
        "message": "Organization documents submitted for admin review",
        "verification_id": record.verification_id,
        "verification_status": record.verification_status,
    }


@router.get("/admin/organization-verifications")
def list_organization_verifications(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_admin(current_user)
    rows = db.query(OrganizationVerification).order_by(
        OrganizationVerification.submitted_at.desc()
    ).all()
    return {
        "total": len(rows),
        "verifications": [{
            "verification_id": r.verification_id,
            "user_id": r.user_id,
            "organization_name": r.organization_name,
            "registration_number": r.registration_number,
            "document_path": r.document_path,
            "verification_status": r.verification_status,
            "rejection_reason": r.rejection_reason,
            "submitted_at": r.submitted_at,
            "reviewed_at": r.reviewed_at,
        } for r in rows],
    }


@router.put("/admin/organization-verifications/{verification_id}")
def review_organization_verification(
    verification_id: int,
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_admin(current_user)
    status = str(payload.get("verification_status", "")).upper()
    reason = payload.get("rejection_reason")
    if status not in {"APPROVED", "REJECTED"}:
        raise HTTPException(status_code=400, detail="verification_status must be APPROVED or REJECTED")
    if status == "REJECTED" and not reason:
        raise HTTPException(status_code=400, detail="A rejection_reason is required")

    record = db.query(OrganizationVerification).filter(
        OrganizationVerification.verification_id == verification_id
    ).first()
    if not record:
        raise HTTPException(status_code=404, detail="Organization verification not found")

    record.verification_status = status
    record.rejection_reason = reason if status == "REJECTED" else None
    record.reviewed_by = current_user.user_id
    record.reviewed_at = datetime.utcnow()

    user = db.query(User).filter(User.user_id == record.user_id).first()
    if user:
        user.is_verified = (status == "APPROVED")

    db.commit()
    return {"message": "Organization verification reviewed", "verification_status": status}


@router.get("/admin/resource-offers")
def list_resource_offers(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_admin(current_user)
    rows = db.query(ResourceOffer).order_by(ResourceOffer.created_at.desc()).all()
    return {"total": len(rows), "offers": [{
        "offer_id": r.offer_id, "user_id": r.user_id, "resource_name": r.resource_name,
        "category": r.category, "description": r.description, "quantity": float(r.quantity),
        "unit": r.unit, "item_condition": r.item_condition, "image_path": r.image_path,
        "ai_verification_status": r.ai_verification_status,
        "verification_status": r.verification_status, "status": r.status,
        "expiry_date": r.expiry_date, "pickup_location": r.pickup_location,
        "created_at": r.created_at,
    } for r in rows]}


@router.get("/admin/complaints")
def list_complaints(
    status: str = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_admin(current_user)
    query = db.query(Complaint)
    if status:
        query = query.filter(Complaint.status == status.upper())
    rows = query.order_by(Complaint.created_at.desc()).all()
    return {"total": len(rows), "complaints": [{
        "complaint_id": c.complaint_id, "complainant_id": c.complainant_id,
        "against_user_id": c.against_user_id, "offer_id": c.offer_id,
        "transaction_id": c.transaction_id, "subject": c.subject,
        "description": c.description, "status": c.status,
        "admin_notes": c.admin_notes, "created_at": c.created_at,
        "resolved_at": c.resolved_at,
    } for c in rows]}


@router.post("/complaints")
def create_complaint(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    subject = str(payload.get("subject", "")).strip()
    description = str(payload.get("description", "")).strip()
    if not subject or not description:
        raise HTTPException(status_code=400, detail="subject and description are required")
    complaint = Complaint(
        complainant_id=current_user.user_id,
        against_user_id=payload.get("against_user_id"),
        offer_id=payload.get("offer_id"),
        transaction_id=payload.get("transaction_id"),
        subject=subject[:150],
        description=description,
    )
    db.add(complaint)
    db.commit()
    db.refresh(complaint)
    return {"message": "Complaint submitted", "complaint_id": complaint.complaint_id}


@router.put("/admin/complaints/{complaint_id}")
def update_complaint(
    complaint_id: int,
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_admin(current_user)
    status = str(payload.get("status", "")).upper()
    allowed = {"OPEN", "UNDER_REVIEW", "RESOLVED", "DISMISSED"}
    if status not in allowed:
        raise HTTPException(status_code=400, detail=f"status must be one of {sorted(allowed)}")
    complaint = db.query(Complaint).filter(Complaint.complaint_id == complaint_id).first()
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")
    complaint.status = status
    complaint.admin_notes = payload.get("admin_notes")
    complaint.resolved_by = current_user.user_id if status in {"RESOLVED", "DISMISSED"} else None
    complaint.resolved_at = datetime.utcnow() if status in {"RESOLVED", "DISMISSED"} else None
    db.commit()
    return {"message": "Complaint updated", "status": status}


@router.get("/admin/transactions")
def admin_transaction_monitoring(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    require_admin(current_user)
    rows = db.query(Transaction).order_by(Transaction.created_at.desc()).all()
    results = []
    for t in rows:
        donor = db.query(User).filter(User.user_id == t.donor_id).first()
        receiver = db.query(User).filter(User.user_id == t.receiver_id).first()
        match = db.query(Match).filter(Match.match_id == t.match_id).first() if t.match_id else None
        results.append({
            "transaction_id": t.transaction_id,
            "match_id": t.match_id,
            "offer_id": t.offer_id,
            "request_id": t.request_id,
            "donor_id": t.donor_id,
            "donor_name": donor.name if donor else "Unknown",
            "receiver_id": t.receiver_id,
            "receiver_name": receiver.name if receiver else "Unknown",
            "matched_quantity": float(t.matched_quantity),
            "actual_handed_quantity": float(t.actual_handed_quantity) if t.actual_handed_quantity is not None else None,
            "actual_received_quantity": float(t.actual_received_quantity) if t.actual_received_quantity is not None else None,
            "handover_location": t.handover_location,
            "handover_datetime": t.handover_datetime,
            "delivery_status": t.delivery_status,
            "delay_or_cancel_reason": t.delay_or_cancel_reason,
            "receipt_notes": t.receipt_notes,
            "created_at": t.created_at,
            "receipt_confirmed_at": t.receipt_confirmed_at,
            "match_status": match.match_status if match else None,
        })
    return {"total_transactions": len(results), "transactions": results}
