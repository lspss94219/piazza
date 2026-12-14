from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas import LoginRequest, RegisterRequest, TokenOut, UserOut
from app.security import create_token, password_hasher, unauthorized

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    status_code=201,
    response_model=UserOut,
    responses={409: {"description": "Email already registered"}},
)
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    user = User(
        email=data.email.lower(),
        password_hash=password_hasher.hash(data.password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Email already registered")
    return user


@router.post(
    "/login",
    response_model=TokenOut,
    responses={401: {"description": "Incorrect email or password"}},
)
def login(data: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == data.email.lower()))
    if user is None or not password_hasher.verify(data.password, user.password_hash):
        raise unauthorized("Incorrect email or password")
    return TokenOut(access_token=create_token(user.id))