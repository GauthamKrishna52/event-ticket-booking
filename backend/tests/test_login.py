import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.mark.anyio
@pytest.mark.parametrize("anyio_backend", ["asyncio"])
async def test_login_returns_access_token_for_valid_credentials(anyio_backend, auth_db):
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
