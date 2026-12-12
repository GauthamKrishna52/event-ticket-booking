import asyncio
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from threading import Barrier
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import MetaData, Table, delete, select
from sqlalchemy.orm import Session

from app.auth.models import User
from app.auth.tokens import create_access_token
from app.bookings.models import Booking
from app.database import get_engine, get_session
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


@pytest.mark.anyio
@pytest.mark.parametrize("anyio_backend", ["asyncio"])
@pytest.mark.parametrize(
    ("tickets", "expected_status", "error_type"),
    [
        pytest.param(0, 422, "greater_than_equal", id="zero"),
        pytest.param(-1, 422, "greater_than_equal", id="negative"),
        pytest.param(1.5, 422, "int_type", id="fractional"),
        pytest.param("5", 422, "int_type", id="numeric-string"),
        pytest.param(True, 422, "int_type", id="boolean"),
        pytest.param(6, 409, None, id="exceeds-available-seats"),
    ],
)
async def test_invalid_ticket_count_preserves_seats(
    anyio_backend, auth_db, monkeypatch, tickets, expected_status, error_type
):
    monkeypatch.setenv("JWT_SECRET_KEY", "test-signing-key-for-bookings-tests-only")
    with Session(auth_db, join_transaction_mode="create_savepoint") as session:
        user = User(email="ticket-count@example.com", password_hash="unused")
        event = Event(
            code="TICKET-LIMIT",
            name="Evening concert",
            venue="Town Hall",
            category="concert",
            starts_at=datetime.now(UTC) + timedelta(days=1),
            ticket_price=Decimal("100.00"),
            available_seats=5,
        )
        session.add_all([user, event])
        session.flush()
        event_id = event.id
        token = create_access_token(user.id)
        session.commit()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        response = await client.post(
            f"/api/events/{event_id}/book",
            headers={"Authorization": f"Bearer {token}"},
            json={"tickets": tickets},
        )

    assert response.status_code == expected_status, response.text
    detail = response.json()["detail"]
    if error_type is None:
        assert detail == "Not enough seats available."
    else:
        assert any(
            error["loc"] == ["body", "tickets"]
            and error["type"] == error_type
            and error["msg"]
            for error in detail
        ), detail

    with Session(auth_db) as session:
        assert session.get(Event, event_id).available_seats == 5
        booking_ids = session.scalars(
            select(Booking.id).where(Booking.event_id == event_id)
        ).all()
        assert booking_ids == []


@pytest.mark.anyio
@pytest.mark.parametrize("anyio_backend", ["asyncio"])
async def test_cannot_book_a_past_event(anyio_backend, auth_db, monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "test-signing-key-for-bookings-tests-only")
    with Session(auth_db, join_transaction_mode="create_savepoint") as session:
        user = User(email="past-event@example.com", password_hash="unused")
        event = Event(
            code="PAST-CONCERT",
            name="Evening concert",
            venue="Town Hall",
            category="concert",
            starts_at=datetime.now(UTC) - timedelta(hours=1),
            ticket_price=Decimal("100.00"),
            available_seats=5,
        )
        session.add_all([user, event])
        session.flush()
        event_id = event.id
        token = create_access_token(user.id)
        session.commit()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        response = await client.post(
            f"/api/events/{event_id}/book",
            headers={"Authorization": f"Bearer {token}"},
            json={"tickets": 1},
        )

    assert response.status_code == 409, response.text
    assert response.json()["detail"] == "The event has already started."
    with Session(auth_db) as session:
        assert session.get(Event, event_id).available_seats == 5
        booking_ids = session.scalars(select(Booking.id).where(Booking.event_id == event_id)).all()
        assert booking_ids == []


@pytest.mark.anyio
@pytest.mark.parametrize("anyio_backend", ["asyncio"])
async def test_two_users_compete_for_the_last_seat(anyio_backend, monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "test-signing-key-for-bookings-tests-only")
    engine = get_engine()
    suffix = uuid4().hex
    # Commit the setup so both request transactions can see the same seat.
    with Session(engine) as setup, setup.begin():
        users = [
            User(email=f"buyer-{i}-{suffix}@example.com", password_hash="unused")
            for i in range(2)
        ]
        event = Event(
            code=f"LAST-{suffix}",
            name="Last seat concert",
            venue="Town Hall",
            category="concert",
            starts_at=datetime.now(UTC) + timedelta(days=1),
            ticket_price=Decimal("100.00"),
            available_seats=1,
        )
        setup.add_all([event, *users])
        setup.flush()
        event_id = event.id
        user_ids = [user.id for user in users]

    ready = Barrier(2, timeout=10)

    def concurrent_session():
        with engine.connect() as connection, Session(connection) as session:
            # Release both requests only after each holds its own connection.
            ready.wait()
            yield session

    try:
        monkeypatch.setitem(app.dependency_overrides, get_session, concurrent_session)
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://testserver"
        ) as client:
            responses = await asyncio.gather(*(
                client.post(
                    f"/api/events/{event_id}/book",
                    headers={"Authorization": f"Bearer {create_access_token(user_id)}"},
                    json={"tickets": 1},
                )
                for user_id in user_ids
            ), return_exceptions=True)

        winners = []
        for user_id, response in zip(user_ids, responses, strict=True):
            if isinstance(response, BaseException):
                raise response
            if response.status_code == 201:
                winners.append(user_id)
            else:
                assert response.status_code == 409, response.text
                assert response.json()["detail"] == "Not enough seats available."
        assert len(winners) == 1

        with Session(engine) as session:
            assert session.get(Event, event_id).available_seats == 0
            booking = session.scalars(select(Booking).where(Booking.event_id == event_id)).one()
            assert booking.user_id == winners[0]
            assert booking.tickets == 1
            assert booking.status == "confirmed"
    finally:
        with engine.begin() as connection:
            connection.execute(delete(Booking).where(Booking.event_id == event_id))
            connection.execute(delete(Event).where(Event.id == event_id))
            connection.execute(delete(User).where(User.id.in_(user_ids)))


@pytest.mark.anyio
@pytest.mark.parametrize("anyio_backend", ["asyncio"])
@pytest.mark.parametrize("admin_operation", ["add-seats", "update-event"])
async def test_adding_seats_preserves_capacity_for_cancellation(
    anyio_backend, auth_db, monkeypatch, admin_operation
):
    monkeypatch.setenv("JWT_SECRET_KEY", "test-signing-key-for-bookings-tests-only")
    seat_limit = 2_147_483_647
    with Session(auth_db, join_transaction_mode="create_savepoint") as session:
        owner = User(email="capacity-owner@example.com", password_hash="unused")
        admin = User(email="capacity-admin@example.com", password_hash="unused", role="admin")
        event = Event(
            code="CAPACITY-LIMIT",
            name="Evening concert",
            venue="Town Hall",
            category="concert",
            starts_at=datetime.now(UTC) + timedelta(days=1),
            ticket_price=Decimal("100.00"),
            available_seats=seat_limit,
        )
        session.add_all([owner, admin, event])
        session.flush()
        event_id = event.id
        owner_headers = {"Authorization": f"Bearer {create_access_token(owner.id)}"}
        admin_headers = {"Authorization": f"Bearer {create_access_token(admin.id)}"}
        session.commit()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        booked = await client.post(
            f"/api/events/{event_id}/book", headers=owner_headers, json={"tickets": 1}
        )
        assert booked.status_code == 201, booked.text
        booking_id = booked.json()["id"]

        if admin_operation == "add-seats":
            changed = await client.post(
                f"/api/events/{event_id}/add-seats", headers=admin_headers, json={"seats": 1}
            )
        else:
            changed = await client.put(
                f"/api/events/{event_id}",
                headers=admin_headers,
                json={
                    "code": "CAPACITY-LIMIT", "name": "Evening concert", "venue": "Town Hall",
                    "category": "concert", "starts_at": (datetime.now(UTC) + timedelta(days=1)).isoformat(),
                    "ticket_price": "100.00", "available_seats": seat_limit,
                },
            )
        assert changed.status_code == 409, changed.text
        with Session(auth_db) as session:
            assert session.get(Event, event_id).available_seats == seat_limit - 1
            assert session.get(Booking, booking_id).status == "confirmed"

        cancelled = await client.post(f"/api/bookings/{booking_id}/cancel", headers=owner_headers)
        assert cancelled.status_code == 200, cancelled.text

    with Session(auth_db) as session:
        assert session.get(Booking, booking_id).status == "cancelled"
        assert session.get(Event, event_id).available_seats == seat_limit


@pytest.mark.anyio
@pytest.mark.parametrize("anyio_backend", ["asyncio"])
async def test_user_cannot_cancel_another_users_booking(anyio_backend, auth_db, monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "test-signing-key-for-bookings-tests-only")
    with Session(auth_db, join_transaction_mode="create_savepoint") as session:
        alice = User(email="alice@example.com", password_hash="unused")
        bob = User(email="bob@example.com", password_hash="unused")
        event = Event(
            code="OWNER-ONLY",
            name="Evening concert",
            venue="Town Hall",
            category="concert",
            starts_at=datetime.now(UTC) + timedelta(days=1),
            ticket_price=Decimal("50.00"),
            available_seats=5,
        )
        session.add_all([alice, bob, event])
        session.flush()
        event_id = event.id
        alice_headers = {"Authorization": f"Bearer {create_access_token(alice.id)}"}
        bob_headers = {"Authorization": f"Bearer {create_access_token(bob.id)}"}
        session.commit()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        booked = await client.post(
            f"/api/events/{event_id}/book", headers=alice_headers, json={"tickets": 2}
        )
        assert booked.status_code == 201, booked.text
        booking_id = booked.json()["id"]

        response = await client.post(f"/api/bookings/{booking_id}/cancel", headers=bob_headers)
        assert response.status_code == 404, response.text

    with Session(auth_db) as session:
        assert session.get(Booking, booking_id).status == "confirmed"
        assert session.get(Event, event_id).available_seats == 3


@pytest.mark.anyio
@pytest.mark.parametrize("anyio_backend", ["asyncio"])
async def test_owner_cannot_cancel_after_event_starts(anyio_backend, auth_db, monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "test-signing-key-for-bookings-tests-only")
    starts_at = datetime.now(UTC) - timedelta(hours=1)
    with Session(auth_db, join_transaction_mode="create_savepoint") as session:
        owner = User(email="late-cancel@example.com", password_hash="unused")
        event = Event(
            code="STARTED-CONCERT",
            name="Evening concert",
            venue="Town Hall",
            category="concert",
            starts_at=starts_at,
            ticket_price=Decimal("50.00"),
            available_seats=3,
        )
        session.add_all([owner, event])
        session.flush()
        booking = Booking(
            user_id=owner.id,
            event_id=event.id,
            tickets=2,
            total_price=Decimal("100.00"),
            booked_at=starts_at - timedelta(days=1),
            status="confirmed",
        )
        session.add(booking)
        session.flush()
        booking_id, event_id = booking.id, event.id
        headers = {"Authorization": f"Bearer {create_access_token(owner.id)}"}
        session.commit()

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        response = await client.post(f"/api/bookings/{booking_id}/cancel", headers=headers)

    assert response.status_code == 409, response.text
    assert response.json()["detail"] == "The event has already started."
    with Session(auth_db) as session:
        assert session.get(Booking, booking_id).status == "confirmed"
        assert session.get(Event, event_id).available_seats == 3


@pytest.mark.anyio
@pytest.mark.parametrize("anyio_backend", ["asyncio"])
async def test_stale_admin_edit_cannot_resell_the_last_seat(anyio_backend, auth_db, monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "test-signing-key-for-bookings-tests-only")
    with Session(auth_db, join_transaction_mode="create_savepoint") as session:
        admin = User(email="admin@example.com", password_hash="unused", role="admin")
        alice = User(email="alice@example.com", password_hash="unused")
        bob = User(email="bob@example.com", password_hash="unused")
        session.add_all([admin, alice, bob])
        session.flush()
        alice_id = alice.id
        admin_headers = {"Authorization": f"Bearer {create_access_token(admin.id)}"}
        alice_headers = {"Authorization": f"Bearer {create_access_token(alice.id)}"}
        bob_headers = {"Authorization": f"Bearer {create_access_token(bob.id)}"}
        session.commit()

    original = {
        "code": "LAST-SEAT-EDIT",
        "name": "Evening concert",
        "venue": "Town Hall",
        "category": "concert",
        "starts_at": (datetime.now(UTC) + timedelta(days=1)).isoformat(),
        "ticket_price": "50.00",
        "available_seats": 1,
    }
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        created = await client.post("/api/events", headers=admin_headers, json=original)
        assert created.status_code == 201, created.text
        event_id = created.json()["id"]
        book_url = f"/api/events/{event_id}/book"

        first = await client.post(book_url, headers=alice_headers, json={"tickets": 1})
        assert first.status_code == 201, first.text
        # The admin changes only the name in the form opened before Alice booked.
        edit = await client.put(
            f"/api/events/{event_id}",
            headers=admin_headers,
            json={**original, "name": "Renamed concert"},
        )
        assert edit.status_code == 409, edit.text
        with Session(auth_db) as session:
            assert session.get(Event, event_id).name == original["name"]

        for details in (
            {"name": "Renamed concert"},
            {**original, "name": "Final concert name", "available_seats": 0},
        ):
            saved = await client.put(f"/api/events/{event_id}", headers=admin_headers, json=details)
            assert saved.status_code == 200, saved.text
            assert saved.json()["name"] == details["name"]
            assert saved.json()["available_seats"] == 0

        second = await client.post(book_url, headers=bob_headers, json={"tickets": 1})
        assert second.status_code == 409, second.text
        assert second.json()["detail"] == "Not enough seats available."

    with Session(auth_db) as session:
        assert session.get(Event, event_id).available_seats == 0
        booking = session.scalars(select(Booking).where(Booking.event_id == event_id)).one()
        assert booking.id == first.json()["id"]
        assert booking.user_id == alice_id
        assert booking.tickets == 1
        assert booking.status == "confirmed"
