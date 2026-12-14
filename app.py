import os
import sqlite3
from datetime import date, datetime

from flask import (Flask, abort, flash, g, jsonify, redirect,
                   render_template, request, session, url_for)

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("DB_PATH", os.path.join(BASE, "restaurant.db"))
ADMIN_KEY = os.environ.get("ADMIN_KEY")          # unset = admin page disabled

SLOTS = [f"{h:02d}:{m}" for h in range(12, 22) for m in ("00", "30")]
DINING_MINUTES = 90      # a table is held this long per booking
MAX_PARTY = 10

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-change-me")


# ---------- database helpers ----------
def init_db():
    """Create restaurant.db from schema.sql + seed.sql on first run."""
    if os.path.exists(DB_PATH):
        return
    con = sqlite3.connect(DB_PATH)
    for f in ("schema.sql", "seed.sql"):
        with open(os.path.join(BASE, f), encoding="utf-8") as fh:
            con.executescript(fh.read())
    con.commit()
    con.close()


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def minutes(hhmm):
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def free_tables(db, d, t, party):
    """Tables that fit the party and have no booking within DINING_MINUTES."""
    tables = db.execute(
        "SELECT * FROM restaurant_tables WHERE capacity >= ? "
        "ORDER BY capacity, table_number", (party,)).fetchall()
    booked = db.execute(
        "SELECT table_id, reservation_time FROM reservations "
        "WHERE reservation_date = ? AND status IN ('Confirmed','Completed')",
        (d,)).fetchall()
    tm = minutes(t)
    busy = {r["table_id"] for r in booked
            if abs(minutes(r["reservation_time"]) - tm) < DINING_MINUTES}
    return [x for x in tables if x["table_id"] not in busy]


def nearby_slots(db, d, t, party, limit=4):
    ok = [s for s in SLOTS if s != t and free_tables(db, d, s, party)]
    ok.sort(key=lambda s: abs(minutes(s) - minutes(t)))
    return sorted(ok[:limit])


# ---------- pages ----------
@app.route("/")
def index():
    return render_template("index.html", slots=SLOTS, today=date.today().isoformat(),
                           max_party=MAX_PARTY, form={}, suggestions=[])


@app.post("/book")
def book():
    f = request.form
    name = f.get("name", "").strip()
    phone = "".join(ch for ch in f.get("phone", "") if ch.isdigit())
    email = f.get("email", "").strip() or None
    d, t = f.get("date", ""), f.get("time", "")
    notes = f.get("notes", "").strip() or None
    errors = []

    try:
        party = int(f.get("party", ""))
    except ValueError:
        party = 0
    try:
        if datetime.strptime(d, "%Y-%m-%d").date() < date.today():
            errors.append("Pick today or a future date.")
    except ValueError:
        errors.append("Pick a valid date.")
    if t not in SLOTS:
        errors.append("Pick a valid time.")
    if not name:
        errors.append("Enter your name.")
    if not 10 <= len(phone) <= 12:
        errors.append("Enter a valid phone number (10 digits).")
    if not 1 <= party <= MAX_PARTY:
        errors.append(f"Party size must be between 1 and {MAX_PARTY}.")
    if email and "@" not in email:
        errors.append("Enter a valid email or leave it blank.")

    db = get_db()
    suggestions = []
    if not errors:
        free = free_tables(db, d, t, party)
        if not free:
            errors.append(f"No table is free at {t} on {d} for {party} guests.")
            suggestions = nearby_slots(db, d, t, party)
        else:
            table = free[0]            # smallest table that fits
            try:
                row = db.execute("SELECT customer_id FROM customers WHERE phone = ?",
                                 (phone,)).fetchone()
                if row:
                    cid = row["customer_id"]
                    db.execute("UPDATE customers SET name = ? WHERE customer_id = ?",
                               (name, cid))
                else:
                    cid = db.execute(
                        "INSERT INTO customers (name, phone, email) VALUES (?,?,?)",
                        (name, phone, email)).lastrowid
                rid = db.execute(
                    "INSERT INTO reservations (customer_id, table_id, reservation_date, "
                    "reservation_time, party_size, special_requests) VALUES (?,?,?,?,?,?)",
                    (cid, table["table_id"], d, t, party, notes)).lastrowid
                db.commit()
                session["last_res"] = rid
                return redirect(url_for("confirmation"))
            except sqlite3.IntegrityError:
                db.rollback()
                errors.append("That email is already used by another customer, "
                              "or the slot was just taken. Please try again.")

    return render_template("index.html", slots=SLOTS, today=date.today().isoformat(),
                           max_party=MAX_PARTY, form=f, errors=errors,
                           suggestions=suggestions), 400


@app.route("/confirmation")
def confirmation():
    rid = session.get("last_res")
    if not rid:
        return redirect(url_for("index"))
    r = get_db().execute(
        "SELECT r.*, c.name, t.table_number, t.location FROM reservations r "
        "JOIN customers c USING (customer_id) "
        "JOIN restaurant_tables t USING (table_id) WHERE reservation_id = ?",
        (rid,)).fetchone()
    if not r:
        return redirect(url_for("index"))
    return render_template("confirmation.html", r=r)


@app.route("/lookup")
def lookup():
    phone = "".join(ch for ch in request.args.get("phone", "") if ch.isdigit())
    rows = []
    if phone:
        rows = get_db().execute(
            "SELECT r.*, t.table_number, t.location FROM reservations r "
            "JOIN customers c USING (customer_id) "
            "JOIN restaurant_tables t USING (table_id) "
            "WHERE c.phone = ? ORDER BY reservation_date DESC, reservation_time DESC",
            (phone,)).fetchall()
    return render_template("lookup.html", phone=phone, rows=rows,
                           today=date.today().isoformat())


@app.post("/cancel/<int:rid>")
def cancel(rid):
    phone = "".join(ch for ch in request.form.get("phone", "") if ch.isdigit())
    db = get_db()
    row = db.execute(
        "SELECT r.reservation_id FROM reservations r JOIN customers c USING (customer_id) "
        "WHERE r.reservation_id = ? AND c.phone = ? AND r.status = 'Confirmed'",
        (rid, phone)).fetchone()
    if row:
        db.execute("UPDATE reservations SET status = 'Cancelled' WHERE reservation_id = ?",
                   (rid,))
        db.commit()
        flash("Reservation cancelled.")
    else:
        flash("Couldn't cancel that reservation.")
    return redirect(url_for("lookup", phone=phone))


@app.route("/api/availability")
def availability():
    d, t = request.args.get("date", ""), request.args.get("time", "")
    try:
        party = int(request.args.get("party", "2"))
        datetime.strptime(d, "%Y-%m-%d")
    except ValueError:
        return jsonify(error="bad input"), 400
    if t not in SLOTS:
        return jsonify(error="bad time"), 400
    free = free_tables(get_db(), d, t, party)
    return jsonify(available=len(free), tables=[x["table_number"] for x in free])


@app.route("/admin")
def admin():
    if not ADMIN_KEY or request.args.get("key") != ADMIN_KEY:
        abort(404)
    rows = get_db().execute(
        "SELECT * FROM upcoming_reservations").fetchall()
    return render_template("admin.html", rows=rows)


init_db()

if __name__ == "__main__":
    app.run(debug=True)
