-- ==============================================================================
-- SAMPLE VALIDATION DATA - PHYSICAL MODEL v2
-- Validates all 3 Milestones and the 10 Database Validation Questions (SQLite / MySQL)
-- Passwords (real PBKDF2-HMAC-SHA256 hashes):
--   admin@aventura.cl -> Admin1234!
--   ana@cliente.cl, pedro@cliente.cl, sofia@cliente.cl -> Cliente1234!
-- ==============================================================================

-- 1. Users (Strictly 'admin' and 'client' roles)
INSERT INTO users (id, full_name, email, password_hash, role, created_at) VALUES
(1, 'Administrador General', 'admin@aventura.cl', 'pbkdf2:sha256:100000$1cb416e37d2a8d4aaf17548299dc04d4$c12f86124ef4100cde8d2518f5b39f2b4770b5709b5d9ebc388f38ba523ca2f4', 'admin', '2026-11-01 09:00:00'),
(2, 'Ana Martínez', 'ana@cliente.cl', 'pbkdf2:sha256:100000$1fdf6875cfe0fe0d4f85d0c42b0b5651$4ab320ba1886fa6fc0d6572e536599cc64d2624051e83f0b421889542ebff3c8', 'client', '2026-11-10 10:00:00'),
(3, 'Pedro Gómez', 'pedro@cliente.cl', 'pbkdf2:sha256:100000$f529dc3b0b7ae5fc473e98bd15920656$3c691cc2ce51aeb6134ee133716e43d00d092faf25424b3dcbcf1c4ec6d86d9d', 'client', '2026-11-10 10:05:00'),
(4, 'Sofía Rojas', 'sofia@cliente.cl', 'pbkdf2:sha256:100000$a440dfba6d1532286d9e66508a591fc6$84eeb464b1092e9f3eda3f0ebc420f0db9414f278d3a1128b455d4f712c88c15', 'client', '2026-11-10 10:10:00');

-- 2. Destinations (Milestone 1: Santiago, Mendoza, Buenos Aires - Mendoza later retired)
INSERT INTO destinations (id, name, country, description, base_cost, is_active) VALUES
(1, 'Santiago', 'Chile', 'Capital cordillerana y centro histórico.', 120000.00, 1),
(2, 'Mendoza', 'Argentina', 'Ruta del vino y Cordillera de los Andes.', 180000.00, 0),
(3, 'Buenos Aires', 'Argentina', 'Ciudad cosmopolita, tango y gastronomía.', 220000.00, 1);

-- 3. Travel Packages (Milestone 2: At least 2 ordered destinations per package)
INSERT INTO packages (id, name, description, base_price, is_active) VALUES
(1, 'Travesía Andina y Río de la Plata', 'Circuito clásico cruzando la cordillera.', 520000.00, 1),
(2, 'Escapada Binacional Express', 'Santiago y Buenos Aires directo.', 340000.00, 1);

-- 4. Ordered Itinerary Stops
INSERT INTO package_destinations (id, package_id, destination_id, visit_order) VALUES
(1, 1, 1, 1), -- Package 1, Stop 1: Santiago
(2, 1, 2, 2), -- Package 1, Stop 2: Mendoza
(3, 1, 3, 3), -- Package 1, Stop 3: Buenos Aires
(4, 2, 1, 1), -- Package 2, Stop 1: Santiago
(5, 2, 3, 2); -- Package 2, Stop 2: Buenos Aires

-- 5. Scheduled Departures (Same Package 1 offered on 2 independent dates)
-- Departure 1 (3-slot Mini Challenge: Ana takes 2, Pedro asks 2 [rejected], Sofia takes 1 -> 0 remain, status 'closed')
INSERT INTO package_departures (id, package_id, start_date, end_date, price, total_slots, available_slots, status) VALUES
(1, 1, '2026-12-05', '2026-12-12', 550000.00, 3, 0, 'closed'),
(2, 1, '2027-01-15', '2027-01-22', 590000.00, 10, 8, 'open'),
(3, 2, '2026-11-01', '2026-11-05', 340000.00, 5, 3, 'closed');

-- 6. Reservations (Preserves contracted unit price and itinerary snapshot)
INSERT INTO reservations (id, user_id, departure_id, responsible_user_id, reservation_date, passenger_count, unit_price_snapshot, total_paid, itinerary_snapshot, status) VALUES
(1, 2, 1, 1, '2026-11-20 11:00:00', 2, 550000.00, 1100000.00, '1. Santiago (Chile) -> 2. Mendoza (Argentina) -> 3. Buenos Aires (Argentina)', 'in_progress'),
(2, 4, 1, 1, '2026-11-20 11:15:00', 1, 550000.00, 550000.00, '1. Santiago (Chile) -> 2. Mendoza (Argentina) -> 3. Buenos Aires (Argentina)', 'confirmed'),
(3, 2, 2, 1, '2026-11-25 16:30:00', 2, 590000.00, 1180000.00, '1. Santiago (Chile) -> 2. Mendoza (Argentina) -> 3. Buenos Aires (Argentina)', 'confirmed'),
(4, 3, 3, 1, '2026-10-15 14:00:00', 2, 340000.00, 680000.00, '1. Santiago (Chile) -> 2. Buenos Aires (Argentina)', 'completed');

-- 7. Passengers per Reservation
INSERT INTO reservation_passengers (id, reservation_id, full_name, document_id, travel_status) VALUES
(1, 1, 'Ana Martínez', '18.111.222-3', 'traveling'),
(2, 1, 'Luis Martínez', '19.333.444-5', 'traveling'),
(3, 2, 'Sofía Rojas', '20.555.666-7', 'pending'),
(4, 3, 'Ana Martínez', '18.111.222-3', 'pending'),
(5, 3, 'Camila Soto', '21.777.888-9', 'pending'),
(6, 4, 'Pedro Gómez', '17.222.333-4', 'completed'),
(7, 4, 'María López', '17.444.555-6', 'completed');

-- 8. Stage-by-Stage Trip Progress (Recorded by Administrator ID = 1)
INSERT INTO trip_progress (reservation_id, passenger_id, package_destination_id, stage_status, updated_at, updated_by_user_id, notes) VALUES
(1, 1, 1, 'completed',   '2026-12-05 18:00:00', 1, 'Check-in y city tour Santiago completado.'),
(1, 1, 2, 'in_progress', '2026-12-07 10:00:00', 1, 'En tránsito hacia Mendoza.'),
(1, 1, 3, 'pending',     '2026-12-05 09:00:00', 1, 'Etapa programada para el 09-12.'),
(1, 2, 1, 'completed',   '2026-12-05 18:00:00', 1, 'City tour Santiago completado.'),
(1, 2, 2, 'in_progress', '2026-12-07 10:00:00', 1, 'En tránsito hacia Mendoza.'),
(1, 2, 3, 'pending',     '2026-12-05 09:00:00', 1, 'Etapa programada para el 09-12.'),
(4, 6, 4, 'completed',   '2026-11-02 19:00:00', 1, 'Etapa Santiago finalizada.'),
(4, 6, 5, 'completed',   '2026-11-05 17:00:00', 1, 'Retorno desde Buenos Aires completado.'),
(4, 7, 4, 'completed',   '2026-11-02 19:00:00', 1, 'Etapa Santiago finalizada.'),
(4, 7, 5, 'completed',   '2026-11-05 17:00:00', 1, 'Retorno desde Buenos Aires completado.');
