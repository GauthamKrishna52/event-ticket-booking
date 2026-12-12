import jwt
import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.mark.anyio
@pytest.mark.parametrize("anyio_backend", ["asyncio"])
async def test_login_returns_access_token_for_valid_credentials(
    anyio_backend, auth_db, monkeypatch
):
    signing_key = "test-signing-key-for-login-tests-only"
    monkeypatch.setenv("JWT_SECRET_KEY", signing_key)
    credentials = {"email": "login@example.com", "password": "test-password-123"}

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        registration = await client.post("/api/auth/register", json=credentials)
        assert registration.status_code == 201

        response = await client.post("/api/auth/login", json=credentials)

    assert response.status_code == 200
    result = response.json()
    assert result["token_type"] == "bearer"
    assert isinstance(result["access_token"], str)
    assert result["access_token"].strip()

    claims = jwt.decode(
        result["access_token"],
        signing_key,
        algorithms=["HS256"],
        options={"require": ["sub", "iat", "exp"]},
    )
    assert claims["sub"] == str(registration.json()["id"])
    assert claims["exp"] > claims["iat"]
