# Event Ticket Booking System

## Run the FastAPI backend

Create a PostgreSQL database and use its connection URL in `DATABASE_URL`.
From the project root, with the virtual environment active, run:

```sh
python -m pip install -r backend/requirements.txt
cd backend
export DATABASE_URL='postgresql://USERNAME:PASSWORD@localhost:5432/event_ticket_booking'
python -m alembic upgrade head
python -m uvicorn app.main:app --reload
```

Open [the API docs](http://127.0.0.1:8000/docs) to try registration with
an email and a password of 8 to 128 characters.

## Run the backend tests

Use a separate PostgreSQL database for tests. From the `backend` directory,
point `DATABASE_URL` at that database and run:

```sh
export DATABASE_URL='postgresql://USERNAME:PASSWORD@localhost:5432/event_ticket_booking_test'
python -m alembic upgrade head
python -m pytest -q
```
