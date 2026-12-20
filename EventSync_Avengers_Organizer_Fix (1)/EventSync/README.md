# EventSync – Live Workshop Check-In

**Visual direction:** Avengers-inspired operations command center with a dark iOS Liquid Glass interface. The supplied four reference images are included as local visual assets. This project uses the requirements in the user's master development prompt as its working specification. No official SRS PDF was supplied, so official SRS compliance is not asserted.

## Stack

- Python Flask application factory and Blueprints
- SQLAlchemy ORM through Flask-SQLAlchemy
- SQLite database by default
- Flask-Login session authentication
- Werkzeug password hashing
- Role-based authorization with database-backed `organizer`, `hero`, and `volunteer` roles
- CSRF token validation for state-changing forms

## Windows setup (PowerShell)

```powershell
cd EventSync
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
```

Copy the generated random value into `SECRET_KEY` in `.env`. Then run:

```powershell
flask --app run.py init-db
flask --app run.py create-admin
python run.py
```

Open http://127.0.0.1:5000.

## Roles and accounts

- Public registration creates a Hero account and Hero identification code.
- An Organizer is created securely with `flask --app run.py create-admin`.
- Organizer users can assign Hero, Volunteer, and Organizer roles to existing accounts in Access Control. One account may have Hero and Volunteer simultaneously.
- After login, accounts with multiple roles see the identity selection page. The navigation link lets them return to the role selector and switch without signing out. Every switch is checked against the database-backed role assignment on the server.
- Account activation/deactivation is available in Access Control.

## Mission and session workflow

1. Sign in as Organizer and open Missions.
2. Create a mission with venue, location, dates and capacity.
3. Change its status to `published` or `active`.
4. Open Sessions for that mission and create one or more sessions.
5. A participant registration and check-in token are represented in the database. Token issuance is available through the authenticated `/ops/hero/<participant_id>/issue-token` endpoint for an Organizer, requiring `event_id` and `session_id` form fields and a CSRF token. The raw token is returned once; only its SHA-256 digest is stored.
6. Sign in with Volunteer identity, open Check-in and submit the token. The backend validates expiry, revocation, registration, session capacity and duplicate attendance before recording attendance atomically at the database transaction level.
7. Attendance CSV export is available to Organizers at Commander → Attendance CSV (`/commander/attendance.csv`).

## Database

The ORM models include User, Role, the UserRole association table, Participant, Event, WorkshopSession, Registration, CheckinToken, Checkin, AuditEntry and Notification. Foreign keys, unique constraints and indexes are defined in the models. The database is initialized automatically by the app factory for a fresh install; `flask --app run.py init-db` is also provided.

## Testing

```powershell
pytest -q
```

Tests cover password hashing, dual-role selection and switching, unauthorized role rejection, and database duplicate-attendance constraints. Run the tests after installing all requirements. Test coverage is not a substitute for a complete security review or a missing official SRS.

## Current implementation boundaries

This ZIP is a functional foundation, not a verified completion of every item in the aspirational master prompt. In particular, the current version does not yet provide a full registration approval workflow, complete edit/delete interfaces for every entity, complete participant self-registration to events, token revocation UI, robust cross-session push delivery/SSE, comprehensive analytics/charts, pagination/filtering across all management tables, or exhaustive security and browser/device testing. Those are explicitly outstanding rather than represented as completed. No fabricated analytics are displayed.

## Production hardening

Set a strong secret key, set `COOKIE_SECURE=1` behind HTTPS, configure a production WSGI server, back up the database, apply migrations, add rate limiting and monitoring, and conduct a security review before public deployment. The built-in Flask development server is for local development only.
