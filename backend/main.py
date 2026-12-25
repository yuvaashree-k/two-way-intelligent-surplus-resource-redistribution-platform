
from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from pwdlib import PasswordHash

from database import get_db
from models import User
from schemas import UserCreate

app = FastAPI(
    title="Two Way Intelligent Surplus Resource Redistribution Platform"
)

password_hash = PasswordHash.recommended()


@app.get("/")
def home():
    return {"message": "Surplus Resource Redistribution API is running!"}


@app.post("/register")
def register_user(user: UserCreate, db: Session = Depends(get_db)):

    # Check whether email already exists
    existing_user = db.query(User).filter(
        User.email == user.email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    # Hash the password
    hashed_password = password_hash.hash(user.password)

    # Create new user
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
