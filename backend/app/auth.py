import os
import uuid
from datetime import datetime, timedelta
from typing import Optional

import jwt
from fastapi import APIRouter, Depends, HTTPException, Header
from passlib.context import CryptContext
from pydantic import BaseModel
from sqlalchemy.orm import Session

from .db import get_db
from .models import User

SECRET_KEY = os.getenv("JWT_SECRET", "dev-secret-change-in-production")
ALGORITHM = "HS256"
TOKEN_EXPIRE_HOURS = 48

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
router = APIRouter(prefix="/api", tags=["auth"])

class SignupRequest(BaseModel):
    email: str
    password: str
    city: str = "Bengaluru"
    address: str = "Default Address"
    diet: str = "veg"
    allergens: list[str] = []
    budget: int = 500

class LoginRequest(BaseModel):
    email: str
    password: str

class EvalTokenRequest(BaseModel):
    diet: str = "veg"
    allergens: list[str] = []
    city: str = "Bengaluru"
    budget: int = 500

def create_access_token(user_id: int) -> str:
    payload = {
        "sub": str(user_id),
        "exp": datetime.utcnow() + timedelta(hours=TOKEN_EXPIRE_HOURS),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def get_user_from_token(token: str, db: Session) -> User:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = int(payload.get("sub"))
    except Exception:
        raise HTTPException(401, "Invalid or expired bearer token.")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(401, "User not found.")
    return user

def get_current_user(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> User:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "Missing Bearer token.")
    token = authorization.split(" ", 1)[1].strip()
    return get_user_from_token(token, db)

@router.post("/auth/signup")
def signup(req: SignupRequest, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == req.email).first():
        raise HTTPException(400, "Email already registered.")
    user = User(
        email=req.email,
        password_hash=pwd_context.hash(req.password),
        city=req.city,
        address=req.address,
        diet=req.diet.lower(),
        allergens=[a.lower() for a in req.allergens],
        budget=req.budget,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"token": create_access_token(user.id), "user_id": user.id}

@router.post("/auth/login")
def login(req: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == req.email).first()
    if not user or not pwd_context.verify(req.password, user.password_hash):
        raise HTTPException(401, "Invalid email or password.")
    return {"token": create_access_token(user.id), "user_id": user.id}

@router.post("/eval/token")
def eval_token(req: EvalTokenRequest, db: Session = Depends(get_db)):
    """Creates a fresh isolated user for automated evaluation and returns a bearer token."""
    user = User(
        email=f"eval-{uuid.uuid4().hex[:10]}@twiggy.local",
        password_hash=pwd_context.hash(uuid.uuid4().hex),
        city=req.city,
        address=f"Eval Address, {req.city}",
        diet=req.diet.lower(),
        allergens=[a.lower() for a in req.allergens],
        budget=req.budget,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"token": create_access_token(user.id)}
