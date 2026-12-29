from fastapi.middleware.cors import CORSMiddleware
from auth import create_access_token, get_current_user
from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from pwdlib import PasswordHash

from database import get_db
from models import User, ResourceOffer
from schemas import UserCreate, UserLogin, ResourceOfferCreate
from auth import create_access_token
from database import Base, engine
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Two Way Intelligent Surplus Resource Redistribution Platform"
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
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

@app.get("/profile")
def get_profile(current_user: User = Depends(get_current_user)):

    return {
        "user_id": current_user.user_id,
        "name": current_user.name,
        "email": current_user.email,
        "account_type": current_user.account_type,
        "organization_name": current_user.organization_name,
        "is_verified": current_user.is_verified
    }
@app.post("/resource-offers")
def create_resource_offer(
    offer: ResourceOfferCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    new_offer = ResourceOffer(
        user_id=current_user.user_id,
        category=offer.category,
        description=offer.description,
        quantity=offer.quantity,
        unit=offer.unit,
        item_condition=offer.item_condition,
        expiry_date=offer.expiry_date,
        pickup_location=offer.pickup_location
    )

    db.add(new_offer)
    db.commit()
    db.refresh(new_offer)

    return {
        "message": "Resource offer created successfully!",
        "offer_id": new_offer.offer_id,
        "user_id": new_offer.user_id,
        "category": new_offer.category,
        "status": new_offer.status,
        "ai_verification_status": new_offer.ai_verification_status
    }

@app.post("/resource-offers")
def create_resource_offer(
    offer: ResourceOfferCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    new_offer = ResourceOffer(
        user_id=current_user.user_id,
        category=offer.category,
        description=offer.description,
        quantity=offer.quantity,
        unit=offer.unit,
        item_condition=offer.item_condition,
        expiry_date=offer.expiry_date,
        pickup_location=offer.pickup_location
    )

    db.add(new_offer)
    db.commit()
    db.refresh(new_offer)

    return {
        "message": "Donation submitted successfully!",
        "offer_id": new_offer.offer_id,
        "category": new_offer.category,
        "quantity": float(new_offer.quantity),
        "status": new_offer.status,
        "ai_verification_status": new_offer.ai_verification_status
    }
from transactions import router as transactions_router
app.include_router(transactions_router)
