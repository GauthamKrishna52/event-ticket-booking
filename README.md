# Event Ticket Booking System

## Run the FastAPI backend

Create a PostgreSQL database and use its connection URL in `DATABASE_URL`.
From the project root, with the virtual environment active, run:

```sh
python -m pip install -r backend/requirements.txt
cd backend
export DATABASE_URL='postgresql://USERNAME:PASSWORD@localhost:5432/event_ticket_booking'
python -m alembic upgrade head
export JWT_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
python -m uvicorn app.main:app --reload
```

Open [the API docs](http://127.0.0.1:8000/docs) to try registration with
an email and a password of 8 to 128 characters. Send those same credentials
as JSON to `POST /api/auth/login` to get a bearer access token. Tokens expire
after 30 minutes. Keep the signing key private and reuse it across restarts
when existing tokens need to stay valid.

## Set up an admin account

1. Register the intended admin account through `POST /api/auth/register`, using the API docs at `http://127.0.0.1:8000/docs` if needed. Registration creates a regular user.
2. From the `backend` directory, activate the virtual environment and set `DATABASE_URL` to the same database used by the running app. Run the following command with the email returned by registration.

   ```sh
   python - admin@example.com <<'PYTHON'
   import sys

   from sqlalchemy import update

   from app.auth.models import User
   from app.database import get_engine

   email = sys.argv[1]
   with get_engine().begin() as connection:
       result = connection.execute(
           update(User).where(User.email == email).values(role="admin")
       )
       if result.rowcount != 1:
           raise SystemExit("Account not found. Register it first and check the email.")
   print(f"Admin role granted to {email}.")
   PYTHON
   ```

3. Log in through `POST /api/auth/login`. Use the returned access token as a bearer token to create, update, or delete events and add seats.

## Run the backend tests

Use a separate PostgreSQL database for tests. From the `backend` directory,
point `DATABASE_URL` at that database and run:

```sh
export DATABASE_URL='postgresql://USERNAME:PASSWORD@localhost:5432/event_ticket_booking_test'
python -m alembic upgrade head
python -m pytest -q
```
