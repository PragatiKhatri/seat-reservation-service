# Event Seat Booking API

A backend API built with **FastAPI**, **SQLAlchemy 2.0**, and **PostgreSQL** designed to handle concurrent event seat reservations safely without double-booking, while supporting idempotent request retries.

## Key Features

- **Double-Booking Prevention (Concurrency Control):** Ensures that even under concurrent requests for the same seat, only one booking succeeds (`201 Created`) while competing requests receive a `409 Conflict`.
- **Idempotent Booking Retries:** Uses the `Idempotency-Key` HTTP header so network retries with the same key return the original booking rather than creating duplicate entries.
- **Database Persistence & Seeding:** Powered by PostgreSQL and SQLAlchemy 2.0, with a seed script (`seed.py`) to initialize sample events and seats.
- **Interactive API Documentation:** Auto-generated Swagger UI available at `/docs`.
- **Automated Concurrency & Idempotency Tests:** Verified using `pytest` and multi-threaded HTTP requests (`ThreadPoolExecutor`).

## Tech Stack

- **Framework:** FastAPI
- **ORM:** SQLAlchemy 2.0
- **Database:** PostgreSQL (`psycopg2-binary`)
- **Testing:** Pytest, Requests
- **Server:** Uvicorn

## Project Structure

```text
.
├── app/
│   ├── main.py          # FastAPI application and route definitions
│   ├── models.py        # SQLAlchemy database models (Event, Seat, Booking)
│   ├── schemas.py       # Pydantic request/response schemas
│   └── database.py      # Database engine and session configuration
├── seed.py              # Script to seed initial event and seats (S1-S10)
├── test_bookings.py     # Automated concurrency and idempotency test suite
├── .env                 # Environment variables (excluded from Git)
└── README.md
```

## Setup & Installation

### 1. Clone the Repository & Create Virtual Environment
```bash
git clone <your-repo-url>
cd <your-project-folder>
python -m venv venv
```

Activate the virtual environment:
- **Windows (PowerShell):**
  ```powershell
  .\venv\Scripts\Activate.ps1
  ```
- **macOS/Linux:**
  ```bash
  source venv/bin/activate
  ```

### 2. Install Dependencies
```bash
pip install fastapi uvicorn sqlalchemy psycopg2-binary pydantic python-dotenv pytest requests
```

### 3. Configure Environment Variables
Create a `.env` file in the root directory and set your PostgreSQL connection string:
```env
DATABASE_URL=postgresql+psycopg2://<username>:<password>@localhost:5432/booking_db
```

### 4. Seed the Database
Populate the database with a sample event (`Tech & AI Meetup 2026`) and 10 available seats (`S1`–`S10`):
```bash
python seed.py
```

### 5. Run the Server
```bash
uvicorn app.main:app --reload
```
Open your browser and navigate to `http://127.0.0.1:8000/docs` to test endpoints via Swagger UI.

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/events` | List all available events |
| `GET` | `/seats` | List seats and their current booking status (`AVAILABLE` / `BOOKED`) |
| `POST` | `/bookings` | Book a seat using a required `Idempotency-Key` header |

### Example Booking Request (`POST /bookings`)

**Headers:**
```http
Idempotency-Key: unique-request-key-123
Content-Type: application/json
```

**Request Body:**
```json
{
  "seat_id": 1,
  "user_email": "user@example.com"
}
```

**Responses:**
- `201 Created`: Seat successfully reserved.
- `409 Conflict`: Seat is already booked (`{"detail": "Seat is already booked"}`).
- `404 Not Found`: Invalid `seat_id`.

## Running Automated Tests

Ensure the Uvicorn server is running in one terminal (`uvicorn app.main:app --reload`), then run the test suite in a second terminal:

```bash
pytest -v test_bookings.py
```

The suite validates:
1. **Concurrent Booking Safety:** Fires 20 simultaneous requests for the same seat—verifying exactly 1 succeeds (`201`) and 19 fail cleanly (`409`).
2. **Idempotent Retries:** Sends duplicate requests with the same `Idempotency-Key` and confirms the same booking ID is returned without duplicate database records.