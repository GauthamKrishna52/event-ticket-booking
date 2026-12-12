import pytest
from httpx import ASGITransport, AsyncClient

from sqlalchemy.orm import Session

from app.auth.models import User
from app.auth.service import password_hasher
from app.database import get_engine, get_session
from app.main import app


@pytest.fixture
def registration_db():
    with get_engine().connect() as connection, connection.begin() as transaction:
        def test_session():
            with Session(connection, join_transaction_mode="create_savepoint") as session:
                yield session

        app.dependency_overrides[get_session] = test_session
        try:
            yield connection
        finally:
            app.dependency_overrides.pop(get_session)
            transaction.rollback()


@pytest.mark.anyio
@pytest.mark.parametrize("anyio_backend", ["asyncio"])
async def test_register_returns_created_user(anyio_backend, registration_db):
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

    with Session(registration_db) as session:
        stored_user = session.get(User, user["id"])
        assert stored_user is not None
        assert stored_user.email == user["email"]
        assert stored_user.password_hash != "test-password-123"
        assert password_hasher.verify("test-password-123", stored_user.password_hash)


@pytest.mark.anyio
@pytest.mark.parametrize("anyio_backend", ["asyncio"])
async def test_register_rejects_duplicate_email(anyio_backend, registration_db):
    credentials = {
        "email": "duplicate@example.com",
        "password": "test-password-123",
    }

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        first_response = await client.post("/api/auth/register", json=credentials)
        assert first_response.status_code == 201

        duplicate_response = await client.post("/api/auth/register", json=credentials)

    assert duplicate_response.status_code == 409
    assert duplicate_response.json()["detail"] == "An account with this email already exists."
