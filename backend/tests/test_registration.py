import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.mark.anyio
@pytest.mark.parametrize("anyio_backend", ["asyncio"])
async def test_register_returns_created_user(anyio_backend):
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        response = await client.post(
            "/api/auth/register",
            json={"email": "attendee@example.com", "password": "test-password-123"},
        )

    assert response.status_code == 201
    user = response.json()
    assert user["id"] is not None
    assert user["email"] == "attendee@example.com"
    assert "password" not in user
    assert "hashed_password" not in user
    assert "password_hash" not in user
