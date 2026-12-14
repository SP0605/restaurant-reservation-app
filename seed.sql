-- Sample data
PRAGMA foreign_keys = ON;

INSERT INTO customers (name, phone, email) VALUES
 ('Aarav Sharma',  '9876543210', 'aarav@example.com'),
 ('Priya Patil',   '9123456780', 'priya@example.com'),
 ('Rohan Mehta',   '9988776655', 'rohan@example.com'),
 ('Sneha Kulkarni','9090909090', 'sneha@example.com');

INSERT INTO restaurant_tables (table_number, capacity, location) VALUES
 (1, 2,  'Window'),
 (2, 2,  'Indoor'),
 (3, 4,  'Indoor'),
 (4, 4,  'Outdoor'),
 (5, 6,  'Indoor'),
 (6, 10, 'Private');

INSERT INTO reservations (customer_id, table_id, reservation_date, reservation_time, party_size, status, special_requests) VALUES
 (1, 1, '2026-12-20', '19:00', 2, 'Confirmed', 'Anniversary dinner'),
 (2, 3, '2026-12-20', '20:00', 4, 'Confirmed', NULL),
 (3, 6, '2026-12-21', '19:30', 8, 'Confirmed', 'Birthday cake arriving'),
 (4, 4, '2026-12-22', '13:00', 3, 'Confirmed', 'Vegetarian menu'),
 (1, 2, '2026-12-10', '20:00', 2, 'Completed', NULL),
 (2, 5, '2026-12-11', '19:00', 5, 'Cancelled', 'Changed plans');
