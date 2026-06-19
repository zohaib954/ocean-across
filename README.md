# Ocean Across — Events Platform API

A production-ready Django REST API for an events platform with role-based access control, email OTP verification, event management, and enrollment workflows.

---

## Table of Contents

- [Tech Stack](#tech-stack)
- [Architecture Overview](#architecture-overview)
- [Setup & Installation](#setup--installation)
- [Environment Variables](#environment-variables)
- [Running Locally](#running-locally)
- [Running Tests](#running-tests)
- [API Endpoints](#api-endpoints)
- [Design Decisions](#design-decisions)
- [Tradeoffs](#tradeoffs)

---

## Tech Stack

| Layer | Technology |
|---|---|
| Framework | Django 4.2 + Django REST Framework |
| Auth | JWT via `djangorestframework-simplejwt` |
| Database | PostgreSQL 15 |
| Cache / Broker | Redis 7 |
| Async Tasks | Celery 5 + Celery Beat |
| Email | Mailtrap SMTP (sandbox) |
| Containerization | Docker + docker-compose |
| Deployment | Railway |
| API Docs | drf-spectacular (Swagger UI) |

---

## Architecture Overview

```
ocean-across/
├── config/                  # Django settings, URLs, Celery, WSGI
│   └── settings/
│       ├── base.py          # Shared settings
│       ├── local.py         # Local dev
│       ├── production.py    # Production (Railway)
│       └── test.py          # Test (SQLite + locmem cache)
├── apps/
│   ├── users/               # Auth, OTP, RBAC permissions
│   ├── events/              # Event CRUD + search
│   └── enrollments/         # Enrollment logic + scheduled emails
└── tests/                   # All tests + shared factories
```

**Services:**
- `web` — Gunicorn Django app
- `celery` — Async worker (OTP emails, follow-up emails)
- `celery-beat` — Periodic scheduler (event reminder scanner every 5 min)
- `db` — PostgreSQL
- `redis` — Cache + Celery broker

---

## Setup & Installation

### Prerequisites

- Docker + Docker Compose
- Git

### 1. Clone the repository

```bash
git clone https://github.com/zohaib954/ocean-across.git
cd ocean-across
```

### 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env` with your values (see [Environment Variables](#environment-variables) below).

---

## Environment Variables

| Variable | Description | Example |
|---|---|---|
| `SECRET_KEY` | Django secret key | `django-insecure-change-me` |
| `DEBUG` | Enable debug mode | `True` |
| `ALLOWED_HOSTS` | Comma-separated allowed hosts | `localhost,127.0.0.1` |
| `DATABASE_URL` | PostgreSQL connection URL | `postgres://user:pass@db:5432/ocean_across` |
| `REDIS_URL` | Redis connection URL | `redis://redis:6379/0` |
| `EMAIL_HOST` | SMTP host | `sandbox.smtp.mailtrap.io` |
| `EMAIL_PORT` | SMTP port | `2525` |
| `EMAIL_HOST_USER` | Mailtrap SMTP username | `abc123` |
| `EMAIL_HOST_PASSWORD` | Mailtrap SMTP password | `xyz789` |
| `DEFAULT_FROM_EMAIL` | Sender address | `noreply@oceanacross.com` |

### Mailtrap Setup (for reviewers)

All OTP and notification emails are sent to a **Mailtrap sandbox inbox** — no real emails are delivered.

1. Log in at [mailtrap.io](https://mailtrap.io) with these credentials:
   - **Email:** `reviewer@oceanacross.com` *(replace with actual)*
   - **Password:** `ReviewerPass123` *(replace with actual)*
2. Navigate to **Email Testing → Inboxes → Ocean Across**
3. All OTPs and enrollment emails will appear here in real time

---

## Running Locally

### With Docker (recommended)

```bash
# 1. Build and start all services
docker-compose up --build

# 2. In a separate terminal — create superuser (optional)
docker-compose exec web python manage.py createsuperuser --settings=config.settings.local

# 3. Access the API
http://localhost:8000

# 4. Swagger UI (interactive API docs)
http://localhost:8000/api/docs/

# 5. Django Admin
http://localhost:8000/admin/
```

### Without Docker (manual)

```bash
# 1. Create virtualenv
python -m venv venv && source venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Set environment
export DJANGO_SETTINGS_MODULE=config.settings.local
cp .env.example .env  # fill in values

# 4. Run migrations
python manage.py migrate

# 5. Start Django
python manage.py runserver

# 6. Start Celery worker (separate terminal)
celery -A config worker --loglevel=info

# 7. Start Celery Beat (separate terminal)
celery -A config beat --loglevel=info --scheduler django_celery_beat.schedulers:DatabaseScheduler
```

---

## Running Tests

Tests use SQLite in-memory and locmem cache — **no external services required**.

```bash
# Run all tests
pytest

# With coverage report
pytest --cov=apps --cov-report=term-missing

# Run a specific test file
pytest tests/test_auth.py -v

# Run a specific test class
pytest tests/test_enrollments.py::EnrollTests -v
```

### Test coverage areas

| Suite | Tests | What's covered |
|---|---|---|
| `test_auth.py` | 20 | Signup, OTP unit tests, verify email, login, refresh, me endpoint |
| `test_events.py` | 18 | Facilitator CRUD, ownership, seeker search, filters, pagination |
| `test_enrollments.py` | 22 | Enroll, cancel, capacity limits, past/upcoming lists, RBAC |

---

## API Endpoints

### Auth

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/auth/signup` | None | Register (email, password, role) — no username |
| POST | `/auth/verify-email` | None | Verify OTP |
| POST | `/auth/resend-otp` | None | Resend OTP |
| POST | `/auth/login` | None | Login → access + refresh tokens |
| POST | `/auth/refresh` | None | Rotate refresh token |
| GET | `/auth/me` | JWT | Get current user profile |

### Events (Seeker)

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/events/` | Seeker JWT | Search events with filters |
| GET | `/events/<id>/` | Seeker JWT | Get event detail |

**Query params for search:**
- `location` — partial match
- `language` — exact match (case-insensitive)
- `starts_after` — ISO datetime
- `starts_before` — ISO datetime
- `q` — search title and description
- `ordering` — `starts_at` (default), `-starts_at`, `title`, `-title`
- `page`, `page_size`

### Events (Facilitator)

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/events/my/` | Facilitator JWT | List own events with enrollment stats |
| POST | `/events/my/` | Facilitator JWT | Create event |
| GET | `/events/my/<id>/` | Facilitator JWT | Get own event detail |
| PUT | `/events/my/<id>/` | Facilitator JWT | Full update (own events only) |
| PATCH | `/events/my/<id>/` | Facilitator JWT | Partial update (own events only) |
| DELETE | `/events/my/<id>/` | Facilitator JWT | Delete (own events only) |

### Enrollments (Seeker)

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| GET | `/enrollments/` | Seeker JWT | All my enrollments |
| GET | `/enrollments/upcoming/` | Seeker JWT | Active enrollments for future events |
| GET | `/enrollments/past/` | Seeker JWT | Enrollments for ended events |
| POST | `/enrollments/<event_id>/enroll/` | Seeker JWT | Enroll in an event |
| POST | `/enrollments/<enrollment_id>/cancel/` | Seeker JWT | Cancel enrollment |

### Docs

| URL | Description |
|---|---|
| `/api/docs/` | Swagger UI |
| `/api/schema/` | OpenAPI schema (JSON) |
| `/admin/` | Django admin |

---

## API Response Format

### Success (paginated list)
```json
{
  "count": 42,
  "next": "http://localhost:8000/events/?page=2",
  "previous": null,
  "results": [...]
}
```

### Error
```json
{
  "detail": "This event is fully booked.",
  "code": "event_full"
}
```

---

## Design Decisions

### 1. Default Django User model + OneToOne Profile
The assessment requires the default `User` model. A `UserProfile` extends it via OneToOne to store `role` and `is_email_verified`. Username is auto-generated internally (`email_prefix + counter`) and never exposed via any API endpoint.

### 2. OTP in Redis (not DB)
OTPs are ephemeral — storing them in Redis with a 5-minute TTL is cleaner than a DB table that needs periodic cleanup. Redis also gives atomic operations for attempt counting.

### 3. Capacity check with `select_for_update()`
When a seeker enrolls, the event row is locked inside a `transaction.atomic()` block before the capacity check. This prevents two concurrent enrollments from both passing the check and both getting the last seat. A `UniqueConstraint` partial index on `(event, seeker) WHERE status='enrolled'` acts as a DB-level safety net.

### 4. Partial UniqueConstraint on Enrollment
`unique_active_enrollment` only fires when `status='enrolled'`. This allows a seeker to cancel and re-enroll — which is a natural user journey — without hitting a unique violation.

### 5. Email scheduling via Celery
- **Follow-up email** — scheduled with `countdown=3600` at enrollment time. No polling needed.
- **Reminder email** — Celery Beat scans every 5 minutes for events starting in 55–65 minutes. A Redis flag (`reminder_sent:{enrollment_id}`) prevents duplicate sends across scan cycles.

### 6. Annotated querysets to avoid N+1
All list views use `annotate(enrolled_count=Count(...))` rather than calling `event.total_enrollments` per row. This keeps list endpoints to a single DB query regardless of result size.

### 7. Separate settings per environment
`base.py → local.py / production.py / test.py` — test settings use SQLite in-memory and locmem cache so the full test suite runs with zero external dependencies.

---

## Tradeoffs

| Decision | Tradeoff |
|---|---|
| OTP via Redis | Requires Redis even for local dev; mitigated by docker-compose |
| Celery Beat for reminders | Beat must be running; reminder has a ±5 min window vs exact scheduling |
| OneToOne profile vs custom User | Keeps assessment constraint (default User); adds one join per auth check |
| SQLite for tests | Fast and dependency-free; SQL dialect differences could mask edge cases |
| No token blacklisting | Refresh token rotation enabled but no blacklist; tradeoff is simplicity vs strict revocation |

---

## Deployed URL

**Base URL:** `https://ocean-across.up.railway.app`

> Swagger UI: `https://ocean-across.up.railway.app/api/docs/`
