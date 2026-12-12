import os
from datetime import UTC, datetime, timedelta

import jwt


def create_access_token(user_id: int) -> str:
    signing_key = os.environ.get("JWT_SECRET_KEY", "")
    if len(signing_key.encode()) < 32:
        raise RuntimeError("Set JWT_SECRET_KEY to a secret of at least 32 bytes.")

    now = datetime.now(UTC)
    return jwt.encode(
        {"sub": str(user_id), "iat": now, "exp": now + timedelta(minutes=30)},
        signing_key,
        algorithm="HS256",
    )
