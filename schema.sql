-- Restaurant Reservation System: schema (SQLite)
PRAGMA foreign_keys = ON;

DROP VIEW  IF EXISTS upcoming_reservations;
DROP TABLE IF EXISTS reservations;
DROP TABLE IF EXISTS restaurant_tables;
DROP TABLE IF EXISTS customers;

CREATE TABLE customers (
    customer_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    phone       TEXT NOT NULL,
    email       TEXT UNIQUE
);

CREATE TABLE restaurant_tables (
    table_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    table_number INTEGER NOT NULL UNIQUE,
    capacity     INTEGER NOT NULL CHECK (capacity > 0),
    location     TEXT NOT NULL CHECK (location IN ('Indoor','Outdoor','Window','Private'))
);

CREATE TABLE reservations (
    reservation_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id      INTEGER NOT NULL REFERENCES customers(customer_id) ON DELETE CASCADE,
    table_id         INTEGER NOT NULL REFERENCES restaurant_tables(table_id),
    reservation_date TEXT NOT NULL,              -- YYYY-MM-DD
    reservation_time TEXT NOT NULL,              -- HH:MM (24h)
    party_size       INTEGER NOT NULL CHECK (party_size > 0),
    status           TEXT NOT NULL DEFAULT 'Confirmed'
                     CHECK (status IN ('Confirmed','Cancelled','Completed','No-Show')),
    special_requests TEXT,
    created_at       TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- A table cannot be double-booked for the same slot (cancelled bookings don't count)
CREATE UNIQUE INDEX idx_no_double_booking
    ON reservations (table_id, reservation_date, reservation_time)
    WHERE status IN ('Confirmed','Completed');

CREATE INDEX idx_res_date ON reservations (reservation_date);

-- Party size must fit the table
CREATE TRIGGER trg_check_capacity
BEFORE INSERT ON reservations
BEGIN
    SELECT RAISE(ABORT, 'Party size exceeds table capacity')
    WHERE NEW.party_size > (SELECT capacity FROM restaurant_tables WHERE table_id = NEW.table_id);
END;

-- Handy view
CREATE VIEW upcoming_reservations AS
SELECT r.reservation_id, r.reservation_date, r.reservation_time,
       c.name AS customer, c.phone, t.table_number, t.location,
       r.party_size, r.status, r.special_requests
FROM reservations r
JOIN customers c        ON c.customer_id = r.customer_id
JOIN restaurant_tables t ON t.table_id   = r.table_id
WHERE r.status = 'Confirmed' AND r.reservation_date >= date('now')
ORDER BY r.reservation_date, r.reservation_time;
