from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError
from sqlalchemy.orm import Session

from app.auth.models import User
from app.auth.tokens import decode_access_token
from app.database import get_session


bearer_scheme = HTTPBearer(auto_error=False)


async def require_user_id(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> int:
    if credentials is not None:
        try:
            return decode_access_token(credentials.credentials)
        except (InvalidTokenError, ValueError):
            pass

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="A valid bearer token is required.",
        headers={"WWW-Authenticate": "Bearer"},
    )


def require_admin(
    user_id: Annotated[int, Depends(require_user_id)],
    session: Annotated[Session, Depends(get_session)],
) -> None:
    user = session.get(User, user_id)
    if user is None or user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin permission is required.",
        )
