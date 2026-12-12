from pwdlib import PasswordHash
from sqlalchemy.orm import Session

from app.auth.repository import find_user_by_email, insert_user
from app.auth.schemas import AccessToken, LoginRequest, RegisteredUser, RegistrationRequest
from app.auth.tokens import create_access_token


password_hasher = PasswordHash.recommended()
_dummy_password_hash = password_hasher.hash("unused-login-password")


class InvalidCredentials(Exception):
    pass


def register_user(session: Session, request: RegistrationRequest) -> RegisteredUser:
    password_hash = password_hasher.hash(request.password.get_secret_value())
    with session.begin():
        user = insert_user(session, request.email, password_hash)
        return RegisteredUser(id=user.id, email=user.email)


def login_user(session: Session, request: LoginRequest) -> AccessToken:
    user = find_user_by_email(session, request.email)
    # Perform password verification even when the email is unknown.
    password_hash = user.password_hash if user is not None else _dummy_password_hash
    password_matches = password_hasher.verify(request.password.get_secret_value(), password_hash)
    if user is None or not password_matches:
        raise InvalidCredentials

    return AccessToken(access_token=create_access_token(user.id))
