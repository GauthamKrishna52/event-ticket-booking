from pwdlib import PasswordHash
from sqlalchemy.orm import Session

from app.auth.repository import insert_user
from app.auth.schemas import RegisteredUser, RegistrationRequest


password_hasher = PasswordHash.recommended()


def register_user(session: Session, request: RegistrationRequest) -> RegisteredUser:
    password_hash = password_hasher.hash(request.password.get_secret_value())
    with session.begin():
        user = insert_user(session, request.email, password_hash)
        return RegisteredUser(id=user.id, email=user.email)
