# Spice Garden: Restaurant Reservation System

A web app where guests book a restaurant table online. Built with **Python (Flask)** and **SQLite**, with the booking rules enforced in the database itself.

**Live demo:** _add your Render link here after deploying_

## Features
- Book a table by date, time, party size and contact details
- Live "tables available" check while filling in the form
- Automatic table assignment (smallest table that fits), held for 90 minutes
- No double bookings: enforced by a unique index in the database
- Party size checked against table capacity by a database trigger
- Suggests nearby free times when a slot is full
- "My bookings" page to look up and cancel by phone number
- Optional staff page listing upcoming reservations (`/admin?key=...`)

## Tech stack
| Layer | Tool |
|---|---|
| Backend | Python 3, Flask |
| Database | SQLite (schema, trigger, view and sample queries in plain SQL) |
| Frontend | HTML templates (Jinja2), a little vanilla JavaScript |
| Hosting | Gunicorn, deployable on Render |

## Project structure
```
app.py             Flask routes and booking logic
schema.sql         Tables, constraints, unique index, trigger, view
seed.sql           Sample customers, tables and reservations
queries.sql        Handy SQL for reports and manual changes
templates/         Pages (booking form, confirmation, lookup, admin)
requirements.txt   Python dependencies
Procfile           Start command for hosting platforms
```

## Database design
- `customers`: name, phone, email
- `restaurant_tables`: table number, capacity, location
- `reservations`: links a customer to a table for a date and time, with a status (`Confirmed`, `Cancelled`, `Completed`, `No-Show`)
- Unique index `idx_no_double_booking` blocks the same table, date and time twice (cancelled bookings are ignored)
- Trigger `trg_check_capacity` rejects a party larger than the table
- View `upcoming_reservations` powers the staff page

## Run locally
```powershell
python -m venv venv
venv\Scripts\Activate.ps1        # Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000. The database file `restaurant.db` is created automatically on first run from `schema.sql` and `seed.sql`.

## Configuration
| Environment variable | Purpose |
|---|---|
| `SECRET_KEY` | Signs session cookies. Set a long random value in production |
| `ADMIN_KEY` | Turns on `/admin?key=<value>`. Leave unset to disable |
| `DB_PATH` | Location of the SQLite file |

## Deploy on Render
1. Push this repo to GitHub.
2. On render.com choose **New → Web Service** and connect the repo.
3. Build command: `pip install -r requirements.txt`
4. Start command: `gunicorn app:app`
5. Add `SECRET_KEY` (and optionally `ADMIN_KEY`) as environment variables, then deploy.

On Render's free plan the disk resets on every restart, so bookings return to the sample data. Use Postgres or a persistent disk for real use.

## Limitations and ideas
- Phone-number lookup is not verified (add login or an SMS/email code)
- No email or SMS confirmations
- Opening hours and dining time are constants in `app.py`
- Move to PostgreSQL for permanent hosted storage
