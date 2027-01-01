import os
import uuid

from fastapi import UploadFile, File
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
from auth import create_access_token, get_current_user
from fastapi import FastAPI, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from pwdlib import PasswordHash

from database import get_db, Base, engine
from models import User, ResourceOffer, ResourceRequest, Transaction
from schemas import (
    UserCreate,
    UserLogin,
    ResourceOfferCreate,
    ResourceRequestCreate
)

import json
from pathlib import Path
from verification.ai_verification import verify_resource


app = FastAPI(
    title="Two Way Intelligent Surplus Resource Redistribution Platform"
)
# Image storage setup
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")

os.makedirs(UPLOAD_DIR, exist_ok=True)

app.mount(
    "/uploads",
    StaticFiles(directory=UPLOAD_DIR),
    name="uploads"
)
# Create database tables if they do not exist
Base.metadata.create_all(bind=engine)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5500"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

password_hash = PasswordHash.recommended()


@app.get("/")
def home():
    return {
        "message": "Surplus Resource Redistribution API is running!"
    }


# USER REGISTRATION
@app.post("/register")
def register_user(user: UserCreate, db: Session = Depends(get_db)):

    existing_user = db.query(User).filter(
        User.email == user.email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    hashed_password = password_hash.hash(user.password)

    new_user = User(
        name=user.name,
        email=user.email,
        password_hash=hashed_password,
        phone=user.phone,
        account_type=user.account_type,
        organization_name=user.organization_name,
        address=user.address
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {
        "message": "Registration successful!",
        "user_id": new_user.user_id,
        "name": new_user.name,
        "email": new_user.email,
        "account_type": new_user.account_type
    }


# USER LOGIN
@app.post("/login")
def login_user(user: UserLogin, db: Session = Depends(get_db)):

    existing_user = db.query(User).filter(
        User.email == user.email
    ).first()

    if not existing_user:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    if not password_hash.verify(
        user.password,
        existing_user.password_hash
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    access_token = create_access_token(
        existing_user.user_id,
        existing_user.account_type
    )

    return {
        "message": "Login successful!",
        "access_token": access_token,
        "token_type": "bearer",
        "user_id": existing_user.user_id,
        "name": existing_user.name,
        "account_type": existing_user.account_type
    }


# USER PROFILE

# USER PROFILE
@app.get("/profile")
def get_profile(current_user: User = Depends(get_current_user)):

    return {
        "user_id": current_user.user_id,
        "name": current_user.name,
        "email": current_user.email,
        "phone": current_user.phone,
        "account_type": current_user.account_type,
        "organization_name": current_user.organization_name,
        "address": current_user.address,
        "is_verified": current_user.is_verified
    }



# CREATE RESOURCE OFFER / DONATION
@app.post("/resource-offers")
def create_resource_offer(
    offer: ResourceOfferCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    new_offer = ResourceOffer(
        user_id=current_user.user_id,
        resource_name=offer.resource_name,
        category=offer.category,
        description=offer.description,
        quantity=offer.quantity,
        unit=offer.unit,
        item_condition=offer.item_condition,
        expiry_date=offer.expiry_date,
        pickup_location=offer.pickup_location,
        availability_start=offer.availability_start,
        availability_end=offer.availability_end,
        preparation_date=offer.preparation_date,
        storage_condition=offer.storage_condition,
        packaging_details=offer.packaging_details,
        hygiene_details=offer.hygiene_details
    )

    db.add(new_offer)
    db.commit()
    db.refresh(new_offer)

    return {
        "message": "Donation submitted successfully!",
        "offer_id": new_offer.offer_id,
        "resource_name": new_offer.resource_name,
        "category": new_offer.category,
        "quantity": float(new_offer.quantity),
        "status": new_offer.status,
        "verification_status": new_offer.verification_status,
        "ai_verification_status": new_offer.ai_verification_status
    }


# UPLOAD DONATION IMAGE
@app.post("/resource-offers/{offer_id}/image")

@app.post("/resource-offers/{offer_id}/image")
async def upload_resource_image(
    offer_id: int,
    image: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    donation = db.query(ResourceOffer).filter(
        ResourceOffer.offer_id == offer_id,
        ResourceOffer.user_id == current_user.user_id
    ).first()

    if not donation:
        raise HTTPException(status_code=404, detail="Donation not found")

    allowed_types = ["image/jpeg", "image/png", "image/webp"]

    if image.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail="Only JPG, PNG and WEBP images are allowed"
        )

    image_data = await image.read()

    if not image_data:
        raise HTTPException(status_code=400, detail="Empty image")

    if len(image_data) > 5 * 1024 * 1024:
        raise HTTPException(
            status_code=400,
            detail="Image size must be below 5 MB"
        )

    extension = os.path.splitext(image.filename or "")[1].lower()

    if extension not in [".jpg", ".jpeg", ".png", ".webp"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid image extension"
        )

    filename = f"{uuid.uuid4()}{extension}"
    file_path = os.path.join(UPLOAD_DIR, filename)

    with open(file_path, "wb") as file:
        file.write(image_data)

    donation.image_path = filename

    # Run AI screening
    ai_result = None

    try:
        ai_result = verify_resource(
            image_path=file_path,
            category=donation.category
        )

        donation.ai_verification_status = (
            ai_result["ai_status"]
        )

        donation.ai_verification_details = json.dumps(
            ai_result,
            ensure_ascii=False
        )

    except ValueError:
        # Category is not supported by the current AI models
        donation.ai_verification_status = "NOT_SUPPORTED"
        donation.ai_verification_details = json.dumps({
            "message": "No AI model available for this category",
            "admin_decision_required": True
        })

    except Exception as error:
        # Upload remains saved, but AI failure requires manual review
        donation.ai_verification_status = "PENDING"
        donation.ai_verification_details = json.dumps({
            "message": "AI screening could not be completed",
            "error": str(error),
            "admin_decision_required": True
        })

    db.commit()
    db.refresh(donation)

    return {
        "message": "Donation image uploaded successfully",
        "offer_id": donation.offer_id,
        "image_path": donation.image_path,
        "ai_verification_status": donation.ai_verification_status,
        "ai_verification_details": ai_result
    }


# CREATE RESOURCE REQUEST
@app.post("/resource-requests")
def create_resource_request(
    request: ResourceRequestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    new_request = ResourceRequest(
        user_id=current_user.user_id,
        resource_name=request.resource_name,
        category=request.category,
        description=request.description,
        quantity=request.quantity,
        unit=request.unit,
        urgency=request.urgency,
        required_by=request.required_by,
        delivery_location=request.delivery_location,
        verification_status=(
            "PENDING"
            if current_user.account_type == "INDIVIDUAL"
            else "APPROVED"
        )
    )

    db.add(new_request)
    db.commit()
    db.refresh(new_request)

    return {
        "message": "Resource request submitted successfully!",
        "request_id": new_request.request_id,
        "resource_name": new_request.resource_name,
        "category": new_request.category,
        "quantity": float(new_request.quantity),
        "urgency": new_request.urgency,
        "status": new_request.status,
        "verification_status": new_request.verification_status
    }

# VIEW MY DONATIONS
@app.get("/my-donations")
def get_my_donations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    donations = db.query(ResourceOffer).filter(
        ResourceOffer.user_id == current_user.user_id
    ).all()

    return {
        "total_donations": len(donations),
        "donations": [
            {
                "offer_id": donation.offer_id,
                "resource_name": donation.resource_name,
                "category": donation.category,
                "description": donation.description,
                "quantity": float(donation.quantity),
                "unit": donation.unit,
                "item_condition": donation.item_condition,
                "image_path": donation.image_path,
                "expiry_date": donation.expiry_date,
                "pickup_location": donation.pickup_location,
                "status": donation.status,
                "verification_status": donation.verification_status,
                "created_at": donation.created_at
            }
            for donation in donations
        ]
    }

# VIEW MY RESOURCE REQUESTS
@app.get("/my-requests")
def get_my_requests(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    requests = db.query(ResourceRequest).filter(
        ResourceRequest.user_id == current_user.user_id
    ).all()

    return {
        "total_requests": len(requests),
        "requests": [
            {
                "request_id": request.request_id,
                "resource_name": request.resource_name,
                "category": request.category,
                "description": request.description,
                "quantity": float(request.quantity),
                "unit": request.unit,
                "urgency": request.urgency,
                "required_by": request.required_by,
                "delivery_location": request.delivery_location,
                "status": request.status,
                "verification_status": request.verification_status,
                "created_at": request.created_at
            }
            for request in requests
        ]
    }

# UPDATE DONATION STATUS
@app.put("/resource-offers/{offer_id}/status")
def update_donation_status(
    offer_id: int,
    status: str = Body(..., embed=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    allowed_statuses = ["AVAILABLE", "CANCELLED", "COMPLETED"]

    if status not in allowed_statuses:
        raise HTTPException(
            status_code=400,
            detail="Invalid donation status"
        )

    donation = db.query(ResourceOffer).filter(
        ResourceOffer.offer_id == offer_id,
        ResourceOffer.user_id == current_user.user_id
    ).first()

    if not donation:
        raise HTTPException(
            status_code=404,
            detail="Donation not found"
        )

    donation.status = status
    db.commit()
    db.refresh(donation)

    return {
        "message": "Donation status updated successfully!",
        "offer_id": donation.offer_id,
        "status": donation.status
    }

# UPDATE RESOURCE REQUEST STATUS
@app.put("/resource-requests/{request_id}/status")
def update_resource_request_status(
    request_id: int,
    status: str = Body(..., embed=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    allowed_statuses = ["PENDING", "CANCELLED", "FULFILLED"]

    if status not in allowed_statuses:
        raise HTTPException(
            status_code=400,
            detail="Invalid resource request status"
        )

    resource_request = db.query(ResourceRequest).filter(
        ResourceRequest.request_id == request_id,
        ResourceRequest.user_id == current_user.user_id
    ).first()

    if not resource_request:
        raise HTTPException(
            status_code=404,
            detail="Resource request not found"
        )

    resource_request.status = status
    db.commit()
    db.refresh(resource_request)

    return {
        "message": "Resource request status updated successfully!",
        "request_id": resource_request.request_id,
        "status": resource_request.status
    }

# EDIT DONATION DETAILS
@app.put("/resource-offers/{offer_id}")
def edit_donation(
    offer_id: int,
    offer: ResourceOfferCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    donation = db.query(ResourceOffer).filter(
        ResourceOffer.offer_id == offer_id,
        ResourceOffer.user_id == current_user.user_id
    ).first()

    if not donation:
        raise HTTPException(
            status_code=404,
            detail="Donation not found"
        )

    donation.resource_name = offer.resource_name
    donation.category = offer.category
    donation.description = offer.description
    donation.quantity = offer.quantity
    donation.unit = offer.unit
    donation.item_condition = offer.item_condition
    donation.expiry_date = offer.expiry_date
    donation.pickup_location = offer.pickup_location
    donation.availability_start = offer.availability_start
    donation.availability_end = offer.availability_end
    donation.preparation_date = offer.preparation_date
    donation.storage_condition = offer.storage_condition
    donation.packaging_details = offer.packaging_details
    donation.hygiene_details = offer.hygiene_details

    db.commit()
    db.refresh(donation)

    return {
        "message": "Donation details updated successfully!",
        "offer_id": donation.offer_id,
        "resource_name": donation.resource_name,
        "category": donation.category,
        "quantity": float(donation.quantity),
        "status": donation.status
    }

# EDIT RESOURCE REQUEST DETAILS
@app.put("/resource-requests/{request_id}")
def edit_resource_request(
    request_id: int,
    request: ResourceRequestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    resource_request = db.query(ResourceRequest).filter(
        ResourceRequest.request_id == request_id,
        ResourceRequest.user_id == current_user.user_id
    ).first()

    if not resource_request:
        raise HTTPException(
            status_code=404,
            detail="Resource request not found"
        )

    resource_request.resource_name = request.resource_name
    resource_request.category = request.category
    resource_request.description = request.description
    resource_request.quantity = request.quantity
    resource_request.unit = request.unit
    resource_request.urgency = request.urgency
    resource_request.required_by = request.required_by
    resource_request.delivery_location = request.delivery_location

    db.commit()
    db.refresh(resource_request)

    return {
        "message": "Resource request updated successfully!",
        "request_id": resource_request.request_id,
        "resource_name": resource_request.resource_name,
        "category": resource_request.category,
        "quantity": float(resource_request.quantity),
        "urgency": resource_request.urgency,
        "status": resource_request.status
    }

# DELETE DONATION
@app.delete("/resource-offers/{offer_id}")
def delete_donation(
    offer_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    donation = db.query(ResourceOffer).filter(
        ResourceOffer.offer_id == offer_id,
        ResourceOffer.user_id == current_user.user_id
    ).first()

    if not donation:
        raise HTTPException(
            status_code=404,
            detail="Donation not found"
        )

    if donation.status != "AVAILABLE":
        raise HTTPException(
            status_code=400,
            detail="Only available donations can be deleted"
        )

    db.delete(donation)
    db.commit()

    return {
        "message": "Donation deleted successfully!",
        "offer_id": offer_id
    }

# DELETE RESOURCE REQUEST
@app.delete("/resource-requests/{request_id}")
def delete_resource_request(
    request_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    resource_request = db.query(ResourceRequest).filter(
        ResourceRequest.request_id == request_id,
        ResourceRequest.user_id == current_user.user_id
    ).first()

    if not resource_request:
        raise HTTPException(
            status_code=404,
            detail="Resource request not found"
        )

    if resource_request.status == "FULFILLED":
        raise HTTPException(
            status_code=400,
            detail="Fulfilled requests cannot be deleted"
        )

    db.delete(resource_request)
    db.commit()

    return {
        "message": "Resource request deleted successfully!",
        "request_id": request_id
    }
# ADMIN - VERIFY RESOURCE REQUEST
@app.put("/admin/resource-requests/{request_id}/verification")
def verify_resource_request(
    request_id: int,
    verification_status: str = Body(..., embed=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    # Check whether the logged-in user is an ADMIN
    if current_user.account_type != "ADMIN":
        raise HTTPException(
            status_code=403,
            detail="Only admins can verify resource requests"
        )

    # Allow only APPROVED or REJECTED
    allowed_statuses = ["APPROVED", "REJECTED"]

    if verification_status not in allowed_statuses:
        raise HTTPException(
            status_code=400,
            detail="Invalid verification status"
        )

    # Find the resource request
    resource_request = db.query(ResourceRequest).filter(
        ResourceRequest.request_id == request_id
    ).first()

    if not resource_request:
        raise HTTPException(
            status_code=404,
            detail="Resource request not found"
        )

    # Update verification status
    resource_request.verification_status = verification_status

    db.commit()
    db.refresh(resource_request)

    return {
        "message": "Resource request verification updated successfully!",
        "request_id": resource_request.request_id,
        "verification_status": resource_request.verification_status
    }

# ADMIN - VIEW ALL USERS
@app.get("/admin/users")
def get_all_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Check whether the logged-in user is an ADMIN
    if current_user.account_type != "ADMIN":
        raise HTTPException(
            status_code=403,
            detail="Only admins can view all users"
        )

    users = db.query(User).filter(User.account_type == "NGO").order_by(User.user_id).all()

    return {
        "total_users": len(users),
        "users": [
            {
                "user_id": user.user_id,
                "name": user.name,
                "email": user.email,
                "phone": user.phone,
                "account_type": user.account_type,
                "organization_name": user.organization_name,
                "address": user.address,
                "is_verified": user.is_verified,
                "created_at": user.created_at
            }
            for user in users
        ]
    }

# ADMIN - VIEW ALL DONATIONS
@app.get("/admin/donations")
def get_all_donations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.account_type != "ADMIN":
        raise HTTPException(
            status_code=403,
            detail="Only admins can view all donations"
        )

    donations = db.query(ResourceOffer).order_by(
        ResourceOffer.offer_id
    ).all()

    return {
        "total_donations": len(donations),
        "donations": [
            {
                "offer_id": donation.offer_id,
                "user_id": donation.user_id,
                "resource_name": donation.resource_name,
                "category": donation.category,
                "description": donation.description,
                "quantity": float(donation.quantity),
                "unit": donation.unit,
                "item_condition": donation.item_condition,
                "image_path": donation.image_path,
                "pickup_location": donation.pickup_location,
                "status": donation.status,
                "verification_status": donation.verification_status,
                "created_at": donation.created_at
            }
            for donation in donations
        ]
    }

# ADMIN - VIEW ALL RESOURCE REQUESTS
@app.get("/admin/requests")
def get_all_resource_requests(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.account_type != "ADMIN":
        raise HTTPException(
            status_code=403,
            detail="Only admins can view all resource requests"
        )

    requests = db.query(ResourceRequest).order_by(
        ResourceRequest.request_id
    ).all()

    return {
        "total_requests": len(requests),
        "requests": [
            {
                "request_id": request.request_id,
                "user_id": request.user_id,
                "resource_name": request.resource_name,
                "category": request.category,
                "description": request.description,
                "quantity": float(request.quantity),
                "unit": request.unit,
                "urgency": request.urgency,
                "required_by": request.required_by,
                "delivery_location": request.delivery_location,
                "status": request.status,
                "verification_status": request.verification_status,
                "created_at": request.created_at
            }
            for request in requests
        ]
    }

# ADMIN - VERIFY USERS
@app.put("/admin/users/{user_id}/verification")
def verify_user(
    user_id: int,
    is_verified: bool = Body(..., embed=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.account_type != "ADMIN":
        raise HTTPException(
            status_code=403,
            detail="Only admins can verify users"
        )

    user = db.query(User).filter(
        User.user_id == user_id
    ).first()

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    if user.account_type != "NGO":
        raise HTTPException(
            status_code=400,
            detail="Only NGO/organization accounts can be verified"
        )

    user.is_verified = is_verified

    db.commit()
    db.refresh(user)

    return {
        "message": "User verification updated successfully!",
        "user_id": user.user_id,
        "name": user.name,
        "is_verified": user.is_verified
    }

# ADMIN - VERIFY DONATIONS


@app.put("/admin/resource-offers/{offer_id}/verification")
def verify_donation(
    offer_id: int,
    verification_status: str = Body(..., embed=True),
    rejection_reason: str = Body(None, embed=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.account_type != "ADMIN":
        raise HTTPException(
            status_code=403,
            detail="Only admins can verify donations"
        )

    verification_status = verification_status.upper().strip()

    if verification_status not in ["APPROVED", "REJECTED"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid verification status"
        )

    if verification_status == "REJECTED" and (
        not rejection_reason or not rejection_reason.strip()
    ):
        raise HTTPException(
            status_code=400,
            detail="Rejection reason is required"
        )

    donation = db.query(ResourceOffer).filter(
        ResourceOffer.offer_id == offer_id
    ).first()

    if not donation:
        raise HTTPException(
            status_code=404,
            detail="Donation not found"
        )

    donation.verification_status = verification_status

    if verification_status == "APPROVED":
        donation.status = "AVAILABLE"
        donation.rejection_reason = None
    else:
        donation.status = "REJECTED"
        donation.rejection_reason = rejection_reason.strip()

    db.commit()
    db.refresh(donation)

    return {
        "message": "Donation verification updated successfully!",
        "offer_id": donation.offer_id,
        "verification_status": donation.verification_status,
        "status": donation.status,
        "rejection_reason": donation.rejection_reason
    }



# Member 3 and Member 4 routers
from transactions import router as transactions_router
from member3_admin import router as member3_router
app.include_router(transactions_router)
app.include_router(member3_router)
