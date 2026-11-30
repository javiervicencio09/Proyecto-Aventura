-- ==============================================================================
-- DATOS FICTICIOS DE VALIDACIÓN - MODELO FÍSICO v2
-- Comprueba los 3 Hitos y las 10 Preguntas de Validación (SQLite / MySQL)
-- ==============================================================================

-- 1. Usuarios (Administrador, Operador, Clientes: Ana, Pedro y Sofía)
INSERT INTO users (id, full_name, email, password_hash, role, created_at) VALUES
(1, 'Administrador General', 'admin@aventura.cl', 'pbkdf2:sha256:100000$ejemplo$hash1', 'admin', '2026-11-01 09:00:00'),
(2, 'Guía Operador Sur', 'guia@aventura.cl', 'pbkdf2:sha256:100000$ejemplo$hash2', 'operador', '2026-11-01 09:15:00'),
(3, 'Ana Martínez', 'ana@cliente.cl', 'pbkdf2:sha256:100000$ejemplo$hash3', 'cliente', '2026-11-10 10:00:00'),
(4, 'Pedro Gómez', 'pedro@cliente.cl', 'pbkdf2:sha256:100000$ejemplo$hash4', 'cliente', '2026-11-10 10:05:00'),
(5, 'Sofía Rojas', 'sofia@cliente.cl', 'pbkdf2:sha256:100000$ejemplo$hash5', 'cliente', '2026-11-10 10:10:00');

-- 2. Destinos (Hito 1: Santiago, Buenos Aires, Mendoza - Mendoza luego se retira)
INSERT INTO destinations (id, name, description, base_cost, is_active) VALUES
(1, 'Santiago', 'Capital cordillerana y centro histórico.', 120000.00, 1),
(2, 'Mendoza', 'Ruta del vino y Cordillera de los Andes.', 180000.00, 0), -- Retirado para nuevos viajes
(3, 'Buenos Aires', 'Ciudad cosmopolita, tango y gastronomía.', 220000.00, 1);

-- 3. Paquetes (Hito 2: Paquete X combinando los 3 destinos)
INSERT INTO packages (id, name, description, base_price, is_active) VALUES
(1, 'Travesía Andina y Río de la Plata', 'Circuito clásico cruzando la cordillera.', 520000.00, 1),
(2, 'Escapada Binacional Express', 'Santiago y Buenos Aires directo.', 340000.00, 1);

-- 4. Orden de visita del itinerario
INSERT INTO package_destinations (id, package_id, destination_id, visit_order) VALUES
(1, 1, 1, 1), -- Paquete 1, Parada 1: Santiago
(2, 1, 2, 2), -- Paquete 1, Parada 2: Mendoza
(3, 1, 3, 3), -- Paquete 1, Parada 3: Buenos Aires
(4, 2, 1, 1), -- Paquete 2, Parada 1: Santiago
(5, 2, 3, 2); -- Paquete 2, Parada 2: Buenos Aires

-- 5. Salidas independientes por fecha (Mismo paquete 1 en 2 fechas distintas)
-- Salida 1 (Mini Desafío: 3 cupos iniciales -> Ana toma 2, Pedro pide 2 (rechazada), Sofía toma 1 -> quedan 0)
INSERT INTO package_departures (id, package_id, start_date, end_date, price, total_slots, available_slots, status) VALUES
(1, 1, '2026-12-05', '2026-12-12', 550000.00, 3, 0, 'cerrada'),
(2, 1, '2027-01-15', '2027-01-22', 590000.00, 10, 8, 'abierta'),
(3, 2, '2026-11-01', '2026-11-05', 340000.00, 5, 3, 'cerrada');

-- 6. Reservas (Con snapshot histórico de precio e itinerario)
-- Reserva 1: Ana reserva para 2 pasajeros en Salida 1 (en curso)
-- Reserva 2: Sofía reserva para 1 pasajero en Salida 1 (pendiente)
-- Reserva 3: Ana en Salida 2 (2027) para 2 pasajeros (confirmada)
-- Reserva 4: Pedro en Salida 3 (ya finalizada) para 2 pasajeros
INSERT INTO reservations (id, user_id, departure_id, responsible_user_id, reservation_date, passenger_count, unit_price_snapshot, total_paid, itinerary_snapshot, status) VALUES
(1, 3, 1, 2, '2026-11-20 11:00:00', 2, 550000.00, 1100000.00, '1. Santiago -> 2. Mendoza -> 3. Buenos Aires', 'en_curso'),
(2, 5, 1, 2, '2026-11-20 11:15:00', 1, 550000.00, 550000.00, '1. Santiago -> 2. Mendoza -> 3. Buenos Aires', 'confirmada'),
(3, 3, 2, 1, '2026-11-25 16:30:00', 2, 590000.00, 1180000.00, '1. Santiago -> 2. Mendoza -> 3. Buenos Aires', 'confirmada'),
(4, 4, 3, 2, '2026-10-15 14:00:00', 2, 340000.00, 680000.00, '1. Santiago -> 2. Buenos Aires', 'finalizada');

-- 7. Pasajeros por reserva
INSERT INTO reservation_passengers (id, reservation_id, full_name, document_id, travel_status) VALUES
(1, 1, 'Ana Martínez', '18.111.222-3', 'viajando'),
(2, 1, 'Luis Martínez', '19.333.444-5', 'viajando'),
(3, 2, 'Sofía Rojas', '20.555.666-7', 'pendiente'),
(4, 3, 'Ana Martínez', '18.111.222-3', 'pendiente'),
(5, 3, 'Camila Soto', '21.777.888-9', 'pendiente'),
(6, 4, 'Pedro Gómez', '17.222.333-4', 'finalizado'),
(7, 4, 'María López', '17.444.555-6', 'finalizado');

-- 8. Avance por etapa del viaje (Ejemplo para Ana y Luis en Reserva 1, y Pedro/María en Reserva 4)
INSERT INTO trip_progress (reservation_id, passenger_id, package_destination_id, stage_status, updated_at, updated_by_user_id, notes) VALUES
(1, 1, 1, 'completada', '2026-12-05 18:00:00', 2, 'Check-in y city tour Santiago completado.'),
(1, 1, 2, 'en_curso',   '2026-12-07 10:00:00', 2, 'En tránsito hacia Mendoza.'),
(1, 1, 3, 'pendiente',  '2026-12-05 09:00:00', 2, 'Etapa programada para el 09-12.'),
(1, 2, 1, 'completada', '2026-12-05 18:00:00', 2, 'City tour Santiago completado.'),
(1, 2, 2, 'en_curso',   '2026-12-07 10:00:00', 2, 'En tránsito hacia Mendoza.'),
(1, 2, 3, 'pendiente',  '2026-12-05 09:00:00', 2, 'Etapa programada para el 09-12.'),
(4, 6, 4, 'completada', '2026-11-02 19:00:00', 2, 'Etapa Santiago finalizada.'),
(4, 6, 5, 'completada', '2026-11-05 17:00:00', 2, 'Retorno desde Buenos Aires completado.'),
(4, 7, 4, 'completada', '2026-11-02 19:00:00', 2, 'Etapa Santiago finalizada.'),
(4, 7, 5, 'completada', '2026-11-05 17:00:00', 2, 'Retorno desde Buenos Aires completado.');
