from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import or_
from datetime import datetime

from database import get_db
from auth import get_current_user
from models import User, ResourceOffer, ResourceRequest, Match, Transaction, Notification
from schemas import MatchResponseInput, HandoverUpdateInput, DeliveryStatusInput, ReceiptConfirmInput

router = APIRouter(tags=["Member 4 - Transactions & Delivery"])


def create_notification(db: Session, user_id: int, message: str, transaction_id: int = None):
    notif = Notification(
        user_id=user_id,
        transaction_id=transaction_id,
        message=message
    )
    db.add(notif)


# 1. GET PROPOSED MATCHES FOR LOGGED-IN USER
@router.get("/matches/my")
def get_my_matches(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    matches = db.query(Match).filter(
        or_(Match.donor_id == current_user.user_id, Match.receiver_id == current_user.user_id)
    ).order_by(Match.created_at.desc()).all()

    results = []
    for m in matches:
        offer = db.query(ResourceOffer).filter(ResourceOffer.offer_id == m.offer_id).first()
        donor = db.query(User).filter(User.user_id == m.donor_id).first()
        receiver = db.query(User).filter(User.user_id == m.receiver_id).first()
        results.append({
            "match_id": m.match_id,
            "offer_id": m.offer_id,
            "request_id": m.request_id,
            "role": "DONOR" if m.donor_id == current_user.user_id else "RECEIVER",
            "donor_name": donor.name if donor else "Unknown",
            "receiver_name": receiver.name if receiver else "Unknown",
            "category": offer.category if offer else "Resource",
            "description": offer.description if offer else "",
            "unit": offer.unit if offer else "units",
            "matched_quantity": float(m.matched_quantity),
            "donor_response": m.donor_response,
            "receiver_response": m.receiver_response,
            "match_status": m.match_status,
            "created_at": m.created_at
        })
    return results


# 2. ACCEPT OR REJECT A PROPOSED MATCH
@router.post("/matches/{match_id}/respond")
def respond_to_match(
    match_id: int,
    payload: MatchResponseInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    action = payload.action.upper()
    if action not in ["ACCEPTED", "REJECTED"]:
        raise HTTPException(status_code=400, detail="Action must be ACCEPTED or REJECTED")

    match = db.query(Match).filter(Match.match_id == match_id).first()
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")

    if match.match_status != "PENDING":
        raise HTTPException(status_code=400, detail=f"Match is already {match.match_status}")

    if current_user.user_id == match.donor_id:
        match.donor_response = action
        other_user_id = match.receiver_id
        actor_label = "Donor"
    elif current_user.user_id == match.receiver_id:
        match.receiver_response = action
        other_user_id = match.donor_id
        actor_label = "Receiver"
    else:
        raise HTTPException(status_code=403, detail="You are not part of this match")

    # Handle Rejection
    if action == "REJECTED":
        match.match_status = "REJECTED"
        create_notification(db, other_user_id, f"{actor_label} declined Match #{match.match_id}.")
        db.commit()
        return {"message": "Match rejected", "match_status": match.match_status}

    # Handle Acceptance
    if match.donor_response == "ACCEPTED" and match.receiver_response == "ACCEPTED":
        match.match_status = "CONFIRMED"
        new_txn = Transaction(
            match_id=match.match_id,
            offer_id=match.offer_id,
            request_id=match.request_id,
            donor_id=match.donor_id,
            receiver_id=match.receiver_id,
            matched_quantity=match.matched_quantity,
            delivery_status="CONFIRMED"
        )
        db.add(new_txn)
        db.flush()
        create_notification(db, match.donor_id, f"Match #{match.match_id} confirmed! Transaction #{new_txn.transaction_id} created.", new_txn.transaction_id)
        create_notification(db, match.receiver_id, f"Match #{match.match_id} confirmed! Transaction #{new_txn.transaction_id} created.", new_txn.transaction_id)
        db.commit()
        return {"message": "Both parties accepted! Transaction created.", "match_status": "CONFIRMED", "transaction_id": new_txn.transaction_id}
    else:
        create_notification(db, other_user_id, f"{actor_label} accepted Match #{match.match_id}. Waiting for your confirmation.")
        db.commit()
        return {"message": "Your acceptance is recorded. Waiting for the other party.", "match_status": "PENDING"}


# 3. GET ALL TRANSACTIONS FOR LOGGED-IN USER
@router.get("/transactions/my")
def get_my_transactions(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    txns = db.query(Transaction).filter(
        or_(Transaction.donor_id == current_user.user_id, Transaction.receiver_id == current_user.user_id)
    ).order_by(Transaction.created_at.desc()).all()

    results = []
    for t in txns:
        offer = db.query(ResourceOffer).filter(ResourceOffer.offer_id == t.offer_id).first()
        donor = db.query(User).filter(User.user_id == t.donor_id).first()
        receiver = db.query(User).filter(User.user_id == t.receiver_id).first()
        results.append({
            "transaction_id": t.transaction_id,
            "match_id": t.match_id,
            "role": "DONOR" if t.donor_id == current_user.user_id else "RECEIVER",
            "donor_name": donor.name if donor else "Unknown",
            "donor_phone": donor.phone if donor else "",
            "receiver_name": receiver.name if receiver else "Unknown",
            "receiver_phone": receiver.phone if receiver else "",
            "category": offer.category if offer else "Resource",
            "description": offer.description if offer else "",
            "unit": offer.unit if offer else "units",
            "matched_quantity": float(t.matched_quantity),
            "actual_handed_quantity": float(t.actual_handed_quantity) if t.actual_handed_quantity is not None else None,
            "actual_received_quantity": float(t.actual_received_quantity) if t.actual_received_quantity is not None else None,
            "handover_location": t.handover_location,
            "handover_datetime": t.handover_datetime,
            "handover_notes": t.handover_notes,
            "delivery_status": t.delivery_status,
            "delay_or_cancel_reason": t.delay_or_cancel_reason,
            "receipt_confirmed_at": t.receipt_confirmed_at,
            "receipt_notes": t.receipt_notes,
            "created_at": t.created_at
        })
    return results


# 4. SCHEDULE OR UPDATE HANDOVER DETAILS
@router.put("/transactions/{transaction_id}/handover")
def update_handover(
    transaction_id: int,
    payload: HandoverUpdateInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    txn = db.query(Transaction).filter(Transaction.transaction_id == transaction_id).first()
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")
    if current_user.user_id not in [txn.donor_id, txn.receiver_id]:
        raise HTTPException(status_code=403, detail="Not authorized")
    if txn.delivery_status in ["COMPLETED", "CANCELLED"]:
        raise HTTPException(status_code=400, detail="Cannot modify a closed transaction")

    txn.handover_location = payload.handover_location
    txn.handover_datetime = payload.handover_datetime
    txn.handover_notes = payload.handover_notes
    txn.delivery_status = "HANDOVER_SCHEDULED"

    other_id = txn.receiver_id if current_user.user_id == txn.donor_id else txn.donor_id
    create_notification(
        db, other_id,
        f"Handover scheduled for Transaction #{txn.transaction_id} at {payload.handover_location}.",
        txn.transaction_id
    )
    db.commit()
    return {"message": "Handover details updated!", "delivery_status": txn.delivery_status}


# 5. UPDATE DELIVERY STATUS (HANDED_OVER, DELIVERED, DELAYED, CANCELLED)
@router.put("/transactions/{transaction_id}/status")
def update_delivery_status(
    transaction_id: int,
    payload: DeliveryStatusInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    status = payload.delivery_status.upper()
    if status not in ["HANDED_OVER", "DELIVERED", "DELAYED", "CANCELLED"]:
        raise HTTPException(status_code=400, detail="Invalid status")

    txn = db.query(Transaction).filter(Transaction.transaction_id == transaction_id).first()
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")
    if current_user.user_id not in [txn.donor_id, txn.receiver_id]:
        raise HTTPException(status_code=403, detail="Not authorized")
    if txn.delivery_status in ["COMPLETED", "CANCELLED"]:
        raise HTTPException(status_code=400, detail="Transaction is already closed")

    txn.delivery_status = status
    if payload.actual_handed_quantity is not None:
        txn.actual_handed_quantity = payload.actual_handed_quantity
    if payload.reason:
        txn.delay_or_cancel_reason = payload.reason

    other_id = txn.receiver_id if current_user.user_id == txn.donor_id else txn.donor_id
    msg = f"Transaction #{txn.transaction_id} status updated to {status}."
    if payload.reason:
        msg += f" Reason: {payload.reason}"
    create_notification(db, other_id, msg, txn.transaction_id)

    db.commit()
    return {"message": f"Status updated to {status}", "delivery_status": txn.delivery_status}


# 6. RECEIVER RECEIPT CONFIRMATION OR DISPUTE
@router.post("/transactions/{transaction_id}/confirm-receipt")
def confirm_receipt(
    transaction_id: int,
    payload: ReceiptConfirmInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    txn = db.query(Transaction).filter(Transaction.transaction_id == transaction_id).first()
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")
    if current_user.user_id != txn.receiver_id:
        raise HTTPException(status_code=403, detail="Only the receiver can confirm receipt")

    if payload.actual_received_quantity is not None:
    txn.actual_received_quantity = payload.actual_received_quantity


    if payload.is_received_ok:
        txn.delivery_status = "COMPLETED"
        txn.receipt_confirmed_at = datetime.utcnow()
        create_notification(db, txn.donor_id, f"Receiver confirmed receipt for Transaction #{txn.transaction_id}! Completed.", txn.transaction_id)
        db.commit()
        return {"message": "Receipt confirmed! Transaction completed.", "delivery_status": "COMPLETED"}
    else:
        txn.delivery_status = "DISPUTED"
        create_notification(db, txn.donor_id, f"Receiver reported an issue with Transaction #{txn.transaction_id}: {payload.receipt_notes}", txn.transaction_id)
        db.commit()
        return {"message": "Issue reported and logged.", "delivery_status": "DISPUTED"}


# 7. NOTIFICATIONS
@router.get("/notifications")
def get_notifications(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Notification).filter(
        Notification.user_id == current_user.user_id
    ).order_by(Notification.created_at.desc()).limit(20).all()


@router.put("/notifications/{notification_id}/read")
def mark_notification_read(notification_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    notif = db.query(Notification).filter(
        Notification.notification_id == notification_id,
        Notification.user_id == current_user.user_id
    ).first()
    if notif:
        notif.is_read = True
        db.commit()
    return {"message": "Marked as read"}


# 8. HELPER ENDPOINT TO GENERATE SAMPLE MATCH DATA FOR INDEPENDENT TESTING
@router.post("/transactions/seed-sample")
def seed_sample_match(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    other_user = db.query(User).filter(User.user_id != current_user.user_id).first()
    if not other_user:
        raise HTTPException(status_code=400, detail="Register at least one other user account first so there is a donor and receiver!")

    sample_offer = ResourceOffer(
        user_id=other_user.user_id,
        category="Food",
        description="Fresh Cooked Rice & Dal Packs (Sample Match)",
        quantity=25,
        unit="packets",
        item_condition="Fresh",
        pickup_location="Community Center Gate 2"
    )
    db.add(sample_offer)
    db.flush()

    sample_request = ResourceRequest(
        user_id=current_user.user_id,
        category="Food",
        description="Evening shelter meal request",
        quantity=25,
        unit="packets",
        delivery_location="City Shelter Home"
    )
    db.add(sample_request)
    db.flush()

    sample_match = Match(
        offer_id=sample_offer.offer_id,
        request_id=sample_request.request_id,
        donor_id=other_user.user_id,
        receiver_id=current_user.user_id,
        matched_quantity=25,
        donor_response="ACCEPTED",
        receiver_response="PENDING",
        match_status="PENDING"
    )
    db.add(sample_match)
    create_notification(db, current_user.user_id, "New Match proposed! Donor already accepted—review and confirm.")
    db.commit()
    return {"message": "Sample match created!", "match_id": sample_match.match_id}
