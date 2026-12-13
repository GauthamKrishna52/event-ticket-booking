# Event Ticket Booking System

Find an upcoming event, choose how many tickets to book and review the total before confirming. **My bookings** keeps the ticket history, including cancellations. When an event starts, the ticket stub tears automatically and the cancellation button disappears.

The React frontend uses React Router, Vite and Tailwind CSS. A FastAPI backend handles authentication and bookings, with SQLAlchemy for PostgreSQL access and Alembic for migrations.

[Run locally](#run-locally) · [Create the first event](#create-the-first-event) · [API](#api) · [Test report](#test-report) · [My AI Usage](#my-ai-usage)

## Screenshots

The signed-in screens show the app's React components with sample events and bookings. A new database starts empty.

| Upcoming events | My bookings |
| --- | --- |
| ![Event search and ticket cards showing available, sold-out and free events](docs/screenshots/events.jpg) | ![A confirmed ticket, a torn ticket marked Event started and a cancelled ticket](docs/screenshots/bookings.jpg) |

<details>
<summary>Sign in, review a booking and manage events</summary>

| Sign in | Review booking |
| --- | --- |
| ![Sign-in form with email and password fields](docs/screenshots/sign-in.jpg) | ![Review dialog showing two tickets at 450.00 each and a total of 900.00](docs/screenshots/review.jpg) |

**Manage events**

![Admin view with controls to create, edit and delete events or add seats](docs/screenshots/admin.jpg)

</details>

## Run locally

The setup below uses Bash, Python 3.14 with `venv`, Node.js 22.12 or newer, npm and PostgreSQL with the `createdb` and `psql` tools. The frontend also supports Node.js 20.19 or newer in the 20.x series.

Start PostgreSQL on `localhost:5432`. Use a database role that can create databases, or skip the `createdb` commands if you already have separate application and test databases.

```sh
git clone https://github.com/GauthamKrishna52/event-ticket-booking.git
cd event-ticket-booking
```

### 1. Start the API

From the repository root, replace `USERNAME` and `PASSWORD` with your local PostgreSQL credentials. URL-encode any special characters in the connection URL.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
createdb -h localhost -U USERNAME event_ticket_booking

export DATABASE_URL='postgresql://USERNAME:PASSWORD@localhost:5432/event_ticket_booking'
export JWT_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"

cd backend
python -m alembic upgrade head
python -m uvicorn app.main:app --reload
```

Open the [interactive API docs](http://127.0.0.1:8000/docs) to check that FastAPI is running. Leave this terminal open. The signing key must be at least 32 bytes. Keep it private and reuse it across restarts to keep existing sessions valid.

### 2. Start the frontend

In a second terminal, start from the repository root.

```sh
cd frontend
npm ci
npm run dev
```

Open [Register](http://localhost:5173/register) or use the address Vite prints. Register with an email address and a password of 8 to 128 characters, then sign in. The [Vite configuration](frontend/vite.config.js) forwards `/api` requests to `http://127.0.0.1:8000` during development.

### Create the first event

New accounts have the `user` role. To promote your account, open another terminal and run this command against the **application database**. Replace `USERNAME` with your database role and `admin@example.com` with your registered email address.

```sh
psql -h localhost -U USERNAME -d event_ticket_booking -v admin_email='admin@example.com' <<'SQL'
UPDATE users SET role = 'admin'
WHERE email = :'admin_email'
RETURNING email, role;
SQL
```

Check that the command returns the intended email and `admin`. If it reports `UPDATE 0`, check the registered email and database name.

1. Sign out and back in. Open **Manage events → Create event**.
2. Try **Monsoon Jazz Night** with code `DEMO-JAZZ`, venue **Waterfront Hall**, category **Music**, a future start time, a price of `450.00` and two available seats.
3. Open **Events** and search for `jazz waterfront`. Choose **Book tickets**, select two and confirm the `900.00` total. The event should now show **Sold out**.
4. Open **My bookings** and cancel the booking before the start time. Both seats become available again, and the cancelled ticket stays in your history.

## Booking rules

- **Search** matches all words across the event name, venue, category and code. Combine the search with category, date and price filters, then sort by start time, price or seats left.
- **Booking** requires a positive whole number of tickets and enough seats. The API locks the event row while it checks availability and saves the booking total. If two people request the last seat, only one booking can succeed.
- **Cancellation** applies to the entire booking. Only its owner can cancel it, and the seats return to inventory exactly once.
- **At the start time**, the API closes booking and cancellation. Confirmed tickets display a torn edge and an **Event started** stamp. The stamp reflects the scheduled time. The booking stays confirmed and the app does not record attendance.
- **Event management** keeps seat additions separate from edits to event details. An admin can delete an event only if it has no booking history, including cancellations.

## API

Send `email` and `password` as JSON to `POST /api/auth/login`. Use the returned `access_token` in the `Authorization: Bearer <access_token>` header for protected requests. Tokens expire after 30 minutes. The frontend stores the token in `sessionStorage` and verifies the account through `GET /api/auth/me`.

| Access | Endpoint | Purpose |
| --- | --- | --- |
| Public | `POST /api/auth/register`, `POST /api/auth/login` | Create an account or sign in |
| Signed in | `GET /api/auth/me` | Read the current account and role |
| Signed in | `GET /api/events`, `GET /api/events/search` | List upcoming events or search events, including past ones |
| Signed in | `POST /api/events/{event_id}/book` | Book tickets with `{"tickets": 2}` |
| Signed in | `GET /api/bookings/me` | List your bookings, newest first |
| Signed in | `POST /api/bookings/{booking_id}/cancel` | Cancel your confirmed booking before the event starts |
| Admin | `POST /api/events` | Create an event with a unique code |
| Admin | `PUT /api/events/{event_id}`, `DELETE /api/events/{event_id}` | Update details or delete an event |
| Admin | `POST /api/events/{event_id}/add-seats` | Increase availability with `{"seats": 10}` |

## Test report

These checks ran on revision `b920b57` with Python 3.14, PostgreSQL 18 and Node.js 22. The backend tests ran against a fresh database after all four migrations.

| Check | Result | Coverage |
| --- | --- | --- |
| [Backend tests](backend/tests) | 29 passed | Authentication, permissions, competing bookings, cancellation and stale edits |
| [Frontend tests](frontend/tests) | 8 passed | Filters, ticket totals, booking and cancellation cutoffs, torn tickets and admin forms |
| Production build | Passed | Vite compiled the React app |

### Reproduce the checks

Use a **separate PostgreSQL database** for the backend tests. From the repository root in a new terminal, replace the database credentials as above.

```sh
source .venv/bin/activate
createdb -h localhost -U USERNAME event_ticket_booking_test
export DATABASE_URL='postgresql://USERNAME:PASSWORD@localhost:5432/event_ticket_booking_test'
cd backend
python -m alembic upgrade head
python -m pytest -q
```

For the frontend, start from the repository root after installing dependencies.

```sh
cd frontend
node --test tests/*.test.js
npm run build
```

## My AI Usage

I used ChatGPT and Codex to work through the assessment, write tests and implement parts of the FastAPI backend and React frontend. I also used them to review the booking rules, iterate on the ticket design and prepare this README.

One useful exercise was tracing what happens when an admin opens an event for editing and someone else books the last seat. Saving the old form could put that seat back on sale. I used AI to help turn that scenario into a [regression test](backend/tests/test_bookings.py). The edit form now sends only changed details, and admins add seats through a separate action.

AI made it quicker to compare interface ideas, but I still needed to try the booking flow to decide what worked. I dropped an image-heavy design, kept the ticket layout and changed the booking button to open a review dialog. That gives users a chance to check the quantity and total before committing.

[ChatGPT conversation link](prompts/chatgpt.md)
