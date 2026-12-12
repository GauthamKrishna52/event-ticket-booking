from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth.repository import EmailAlreadyRegistered
from app.auth.schemas import AccessToken, LoginRequest, RegisteredUser, RegistrationRequest
from app.auth.service import InvalidCredentials, login_user, register_user
from app.database import get_session


router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(
    request: RegistrationRequest, session: Annotated[Session, Depends(get_session)]
) -> RegisteredUser:
    try:
        return register_user(session, request)
    except EmailAlreadyRegistered as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        ) from error


@router.post("/login")
def login(
    request: LoginRequest, session: Annotated[Session, Depends(get_session)]
) -> AccessToken:
    try:
        return login_user(session, request)
    except InvalidCredentials as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from error
