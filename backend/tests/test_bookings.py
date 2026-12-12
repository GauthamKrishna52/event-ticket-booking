from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import MetaData, Table, select
from sqlalchemy.orm import Session

from app.auth.models import User
from app.auth.tokens import create_access_token
from app.bookings.models import Booking
from app.events.models import Event
from app.main import app


@pytest.mark.anyio
@pytest.mark.parametrize("anyio_backend", ["asyncio"])
async def test_book_tickets_records_purchase_and_reduces_seats(anyio_backend, auth_db, monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "test-signing-key-for-bookings-tests-only")
    with Session(auth_db, join_transaction_mode="create_savepoint") as session:
        user = User(email="booker@example.com", password_hash="unused")
        event = Event(
            code="BOOK-CONCERT",
            name="Evening concert",
            venue="Town Hall",
            category="concert",
            starts_at=datetime.now(UTC) + timedelta(days=1),
            ticket_price=Decimal("150.25"),
            available_seats=5,
        )
        session.add_all([user, event])
        session.flush()
        user_id, event_id = user.id, event.id
        session.commit()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
        response = await client.post(
            f"/api/events/{event_id}/book",
            headers={"Authorization": f"Bearer {create_access_token(user_id)}"},
            json={"tickets": 2},
        )

    assert response.status_code == 201, response.text
    bookings = Table("bookings", MetaData(), autoload_with=auth_db)
    with Session(auth_db) as session:
        stored = session.execute(
            select(bookings).where(bookings.c.id == response.json()["id"])
        ).mappings().one()
        assert stored["user_id"] == user_id
        assert stored["event_id"] == event_id
        assert stored["tickets"] == 2
        assert stored["total_price"] == Decimal("300.50")
        assert stored["status"] == "confirmed"
        assert stored["booked_at"] is not None
        assert session.get(Event, event_id).available_seats == 3


@pytest.mark.anyio
@pytest.mark.parametrize("anyio_backend", ["asyncio"])
async def test_admin_adds_seats_to_existing_availability(anyio_backend, auth_db, monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "test-signing-key-for-bookings-tests-only")
    with Session(auth_db, join_transaction_mode="create_savepoint") as session:
        admin = User(email="seats-admin@example.com", password_hash="unused", role="admin")
        event = Event(
            code="ADD-SEATS",
            name="Evening concert",
            venue="Town Hall",
            category="concert",
            starts_at=datetime.now(UTC) + timedelta(days=1),
            ticket_price=Decimal("150.25"),
            available_seats=5,
        )
        session.add_all([admin, event])
        session.flush()
        admin_id, event_id = admin.id, event.id
        session.commit()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
        response = await client.post(
            f"/api/events/{event_id}/add-seats",
            headers={"Authorization": f"Bearer {create_access_token(admin_id)}"},
            json={"seats": 3},
        )

    assert response.status_code == 200, response.text
    with Session(auth_db) as session:
        assert session.get(Event, event_id).available_seats == 8


@pytest.mark.anyio
@pytest.mark.parametrize("anyio_backend", ["asyncio"])
async def test_my_bookings_lists_only_the_signed_in_users_bookings(anyio_backend, auth_db, monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "test-signing-key-for-bookings-tests-only")
    now = datetime.now(UTC)
    with Session(auth_db, join_transaction_mode="create_savepoint") as session:
        alice = User(email="alice@example.com", password_hash="unused")
        bob = User(email="bob@example.com", password_hash="unused")
        event = Event(code="SHARED", name="Concert", venue="Hall", category="concert",
                      starts_at=now + timedelta(days=1), ticket_price=Decimal("50"), available_seats=10)
        session.add_all([alice, bob, event])
        session.flush()
        expected_ids = {alice.id: set(), bob.id: set()}
        for owner, status in [(alice, "confirmed"), (alice, "cancelled"), (bob, "confirmed")]:
            booking = Booking(user_id=owner.id, event_id=event.id, tickets=1,
                              total_price=Decimal("50"), booked_at=now, status=status)
            session.add(booking)
            session.flush()
            expected_ids[owner.id].add(booking.id)
        session.commit()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
        for user_id, booking_ids in expected_ids.items():
            response = await client.get(
                "/api/bookings/me",
                headers={"Authorization": f"Bearer {create_access_token(user_id)}"},
            )
            assert response.status_code == 200, response.text
            assert sorted(item["id"] for item in response.json()) == sorted(booking_ids)


@pytest.mark.anyio
@pytest.mark.parametrize("anyio_backend", ["asyncio"])
async def test_owner_can_cancel_and_restore_seats_only_once(anyio_backend, auth_db, monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "test-signing-key-for-bookings-tests-only")
    now = datetime.now(UTC)
    with Session(auth_db, join_transaction_mode="create_savepoint") as session:
        owner = User(email="owner@example.com", password_hash="unused")
        event = Event(
            code="CANCEL", name="Concert", venue="Hall", category="concert",
            starts_at=now + timedelta(days=1), ticket_price=Decimal("50"), available_seats=3,
        )
        session.add_all([owner, event])
        session.flush()
        booking = Booking(
            user_id=owner.id, event_id=event.id, tickets=2, total_price=Decimal("100"),
            booked_at=now, status="confirmed",
        )
        session.add(booking)
        session.flush()
        booking_id, event_id = booking.id, event.id
        headers = {"Authorization": f"Bearer {create_access_token(owner.id)}"}
        session.commit()

    path = f"/api/bookings/{booking_id}/cancel"
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
        response = await client.post(path, headers=headers)
        assert response.status_code == 200, response.text
        with Session(auth_db) as session:
            assert session.get(Booking, booking_id).status == "cancelled"
            assert session.get(Event, event_id).available_seats == 5

        repeated = await client.post(path, headers=headers)
        assert repeated.status_code == 409, repeated.text
        with Session(auth_db) as session:
            assert session.get(Event, event_id).available_seats == 5
