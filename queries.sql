-- Common operations. Run with:  sqlite3 restaurant.db < queries.sql
.headers on
.mode column

.print '--- 1. Upcoming confirmed reservations ---'
SELECT * FROM upcoming_reservations;

.print ''
.print '--- 2. Available tables on 2026-12-20 at 19:00 for 4 people ---'
SELECT t.table_number, t.capacity, t.location
FROM restaurant_tables t
WHERE t.capacity >= 4
  AND t.table_id NOT IN (
      SELECT table_id FROM reservations
      WHERE reservation_date = '2026-12-20'
        AND reservation_time = '19:00'
        AND status IN ('Confirmed','Completed'))
ORDER BY t.capacity;

.print ''
.print '--- 3. Make a new reservation ---'
INSERT INTO reservations (customer_id, table_id, reservation_date, reservation_time, party_size, special_requests)
VALUES (3, 3, '2026-12-20', '19:00', 4, 'Window seat if possible');

.print ''
.print '--- 4. Cancel reservation #2 ---'
UPDATE reservations SET status = 'Cancelled' WHERE reservation_id = 2;

.print ''
.print '--- 5. Reservations per day ---'
SELECT reservation_date, COUNT(*) AS bookings, SUM(party_size) AS total_guests
FROM reservations WHERE status = 'Confirmed'
GROUP BY reservation_date ORDER BY reservation_date;

.print ''
.print '--- 6. Most frequent customers ---'
SELECT c.name, COUNT(*) AS total_reservations
FROM reservations r JOIN customers c USING (customer_id)
WHERE r.status IN ('Confirmed','Completed')
GROUP BY c.customer_id ORDER BY total_reservations DESC;

.print ''
.print '--- 7. Table utilisation ---'
SELECT t.table_number, t.location, COUNT(r.reservation_id) AS bookings
FROM restaurant_tables t
LEFT JOIN reservations r ON r.table_id = t.table_id AND r.status IN ('Confirmed','Completed')
GROUP BY t.table_id ORDER BY bookings DESC;
