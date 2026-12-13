from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth.dependencies import require_user_id
from app.auth.models import User
from app.auth.repository import EmailAlreadyRegistered
from app.auth.schemas import AccessToken, LoginRequest, RegisteredUser, RegistrationRequest, SessionUser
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


@router.get("/me")
def read_session_user(
    user_id: Annotated[int, Depends(require_user_id)],
    session: Annotated[Session, Depends(get_session)],
) -> SessionUser:
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="A valid bearer token is required.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return SessionUser(id=user.id, email=user.email, role=user.role)
