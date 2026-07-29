from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas import LoginRequest, LoginResponse
from app.security import create_access_token, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login", response_model=LoginResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)) -> LoginResponse:
    user = db.scalar(select(User).where(User.email == body.email))

    # Deliberately identical error for "no such user" and "wrong password".
    # Returning a different message for each would let an attacker use the
    # login endpoint to discover which email addresses have accounts.
    invalid_credentials = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid email or password.",
    )

    if user is None:
        raise invalid_credentials
    if not verify_password(body.password, user.hashed_password):
        raise invalid_credentials

    token = create_access_token(
        user_id=user.id, organization_id=user.organization_id, role=user.role
    )
    return LoginResponse(
        access_token=token,
        role=user.role,
        organization_id=str(user.organization_id),
    )
