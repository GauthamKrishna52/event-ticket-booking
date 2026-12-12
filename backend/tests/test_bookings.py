from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import MetaData, Table, select
from sqlalchemy.orm import Session

from app.auth.models import User
from app.auth.tokens import create_access_token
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
