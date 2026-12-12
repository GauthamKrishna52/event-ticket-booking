from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.models import User
from app.auth.tokens import create_access_token
from app.events.models import Event
from app.main import app


@pytest.mark.anyio
@pytest.mark.parametrize("anyio_backend", ["asyncio"])
async def test_list_events_requires_bearer_token(anyio_backend):
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        response = await client.get("/api/events")

    assert response.status_code == 401


@pytest.mark.anyio
@pytest.mark.parametrize("anyio_backend", ["asyncio"])
async def test_list_events_returns_only_upcoming_events_in_start_order(
    anyio_backend, auth_db, monkeypatch
):
    monkeypatch.setenv("JWT_SECRET_KEY", "test-signing-key-for-events-tests-only")
    now = datetime.now(UTC)
    with Session(auth_db, join_transaction_mode="create_savepoint") as session:
        # Insert the later event first so insertion order differs from start order.
        for code, days_until_start in (("LATER", 2), ("PAST", -1), ("SOON", 1)):
            session.add(
                Event(
                    code=code,
                    name=f"{code.title()} concert",
                    venue="Test venue",
                    category="concert",
                    starts_at=now + timedelta(days=days_until_start),
                    ticket_price=Decimal("150.00"),
                    available_seats=20,
                )
            )
        session.commit()

    credentials = {"email": "events@example.com", "password": "test-password-123"}
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        registration = await client.post("/api/auth/register", json=credentials)
        assert registration.status_code == 201
        login = await client.post("/api/auth/login", json=credentials)
        assert login.status_code == 200

        token = login.json()["access_token"]
        response = await client.get(
            "/api/events", headers={"Authorization": f"Bearer {token}"}
        )

    assert response.status_code == 200
    assert [event["code"] for event in response.json()] == ["SOON", "LATER"]


@pytest.mark.anyio
@pytest.mark.parametrize("anyio_backend", ["asyncio"])
async def test_create_event_forbids_regular_user(anyio_backend, auth_db, monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "test-signing-key-for-events-tests-only")
    credentials = {"email": "non-admin@example.com", "password": "test-password-123"}
    event = {
        "code": "ADMIN-ONLY",
        "name": "Test concert",
        "venue": "Test venue",
        "category": "concert",
        "starts_at": (datetime.now(UTC) + timedelta(days=1)).isoformat(),
        "ticket_price": "150.00",
        "available_seats": 20,
    }

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        registration = await client.post("/api/auth/register", json=credentials)
        assert registration.status_code == 201
        login = await client.post("/api/auth/login", json=credentials)
        assert login.status_code == 200

        token = login.json()["access_token"]
        response = await client.post(
            "/api/events", json=event, headers={"Authorization": f"Bearer {token}"}
        )

    assert response.status_code == 403


@pytest.mark.anyio
@pytest.mark.parametrize("anyio_backend", ["asyncio"])
async def test_create_event_persists_event_for_admin(anyio_backend, auth_db, monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "test-signing-key-for-events-tests-only")
    credentials = {"email": "event-admin@example.com", "password": "test-password-123"}
    starts_at = datetime.now(UTC) + timedelta(days=1)
    event = {
        "code": "ADMIN-CONCERT",
        "name": "Admin concert",
        "venue": "Test venue",
        "category": "concert",
        "starts_at": starts_at.isoformat(),
        "ticket_price": "150.00",
        "available_seats": 20,
    }

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        registration = await client.post("/api/auth/register", json=credentials)
        assert registration.status_code == 201

        with Session(auth_db, join_transaction_mode="create_savepoint") as session:
            user = session.get(User, registration.json()["id"])
            assert user is not None
            assert user.role == "user"
            user.role = "admin"
            session.commit()

        login = await client.post("/api/auth/login", json=credentials)
        assert login.status_code == 200

        token = login.json()["access_token"]
        response = await client.post(
            "/api/events", json=event, headers={"Authorization": f"Bearer {token}"}
        )

    assert response.status_code == 201
    created = response.json()
    assert created["code"] == event["code"]

    with Session(auth_db) as session:
        stored = session.get(Event, created["id"])
        assert stored is not None
        assert stored.code == event["code"]
        assert stored.name == event["name"]
        assert stored.venue == event["venue"]
        assert stored.category == event["category"]
        assert stored.starts_at == starts_at
        assert stored.ticket_price == Decimal(event["ticket_price"])
        assert stored.available_seats == event["available_seats"]


@pytest.mark.anyio
@pytest.mark.parametrize("anyio_backend", ["asyncio"])
async def test_search_events_requires_bearer_token(anyio_backend):
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        response = await client.get("/api/events/search", params={"name": "concert"})

    assert response.status_code == 401


@pytest.mark.anyio
@pytest.mark.parametrize("anyio_backend", ["asyncio"])
async def test_update_event_requires_bearer_token(anyio_backend):
    event = {
        "code": "UPDATED-CONCERT",
        "name": "Updated concert",
        "venue": "New venue",
        "category": "concert",
        "starts_at": (datetime.now(UTC) + timedelta(days=1)).isoformat(),
        "ticket_price": "180.00",
        "available_seats": 20,
    }

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        response = await client.put("/api/events/1", json=event)

    assert response.status_code == 401


@pytest.mark.anyio
@pytest.mark.parametrize("anyio_backend", ["asyncio"])
async def test_delete_event_requires_bearer_token(anyio_backend):
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        response = await client.delete("/api/events/1")

    assert response.status_code == 401


@pytest.mark.anyio
@pytest.mark.parametrize("anyio_backend", ["asyncio"])
async def test_create_event_rejects_duplicate_code(anyio_backend, auth_db, monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "test-signing-key-for-events-tests-only")
    with Session(auth_db, join_transaction_mode="create_savepoint") as session:
        admin = User(email="unique-code-admin@example.com", password_hash="unused", role="admin")
        session.add(admin)
        session.flush()
        token = create_access_token(admin.id)
        session.commit()

    event = {
        "code": "CONCERT-101",
        "name": "Original concert",
        "venue": "Town Hall",
        "category": "concert",
        "starts_at": (datetime.now(UTC) + timedelta(days=1)).isoformat(),
        "ticket_price": "150.00",
        "available_seats": 20,
    }
    headers = {"Authorization": f"Bearer {token}"}
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        first = await client.post("/api/events", json=event, headers=headers)
        assert first.status_code == 201, first.text

        duplicate = await client.post(
            "/api/events",
            json={**event, "name": "Different concert"},
            headers=headers,
        )
        assert duplicate.status_code == 409, duplicate.text
        assert duplicate.json()["detail"] == "An event with this code already exists."

    with Session(auth_db) as session:
        stored = session.scalars(select(Event).where(Event.code == event["code"])).one()
        assert stored.id == first.json()["id"]
        assert stored.name == "Original concert"


@pytest.mark.anyio
@pytest.mark.parametrize("anyio_backend", ["asyncio"])
async def test_update_event_rejects_another_events_code(anyio_backend, auth_db, monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "test-signing-key-for-events-tests-only")
    starts_at = datetime.now(UTC) + timedelta(days=1)
    details = {
        "venue": "Town Hall",
        "category": "concert",
        "ticket_price": Decimal("150.00"),
        "available_seats": 20,
    }
    with Session(auth_db, join_transaction_mode="create_savepoint") as session:
        admin = User(email="update-code@example.com", password_hash="unused", role="admin")
        first = Event(code="SHOW-A", name="First show", starts_at=starts_at, **details)
        second = Event(code="SHOW-B", name="Second show", starts_at=starts_at, **details)
        session.add_all([admin, first, second])
        session.flush()
        first_id, second_id = first.id, second.id
        headers = {"Authorization": f"Bearer {create_access_token(admin.id)}"}
        session.commit()

    payload = {
        **details,
        "ticket_price": "150.00",
        "starts_at": starts_at.isoformat(),
        "code": "SHOW-A",
        "name": "Renamed show",
    }
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        response = await client.put(f"/api/events/{second_id}", json=payload, headers=headers)

    assert response.status_code == 409, response.text
    assert response.json()["detail"] == "An event with this code already exists."
    with Session(auth_db) as session:
        first = session.get(Event, first_id)
        second = session.get(Event, second_id)
        assert (first.code, first.name) == ("SHOW-A", "First show")
        assert (second.code, second.name) == ("SHOW-B", "Second show")
