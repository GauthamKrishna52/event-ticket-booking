import os
from datetime import UTC, datetime, timedelta

import jwt


def _signing_key() -> str:
    signing_key = os.environ.get("JWT_SECRET_KEY", "")
    if len(signing_key.encode()) < 32:
        raise RuntimeError("Set JWT_SECRET_KEY to a secret of at least 32 bytes.")

    return signing_key


def create_access_token(user_id: int) -> str:
    now = datetime.now(UTC)
    return jwt.encode(
        {"sub": str(user_id), "iat": now, "exp": now + timedelta(minutes=30)},
        _signing_key(),
        algorithm="HS256",
    )


def decode_access_token(token: str) -> int:
    claims = jwt.decode(
        token,
        _signing_key(),
        algorithms=["HS256"],
        options={"require": ["sub", "iat", "exp"]},
    )
    user_id = int(claims["sub"])
    if user_id <= 0:
        raise ValueError("Invalid token subject.")
    return user_id
