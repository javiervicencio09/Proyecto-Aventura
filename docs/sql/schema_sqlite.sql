-- ==============================================================================
-- MODELO FÍSICO v2 - SQLite
-- Sistema: Viajes Aventura (TI3021 - Sprint 2)
-- Cubre los 3 Hitos: Destinos, Paquetes/Salidas e Itinerario, Reservas/Avance
-- ==============================================================================

PRAGMA foreign_keys = ON;

-- 1. Usuarios del sistema (Administradores, Operadores y Clientes)
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('admin', 'cliente', 'operador')),
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 2. Hito 1: Destinos turísticos (Tabla maestra reutilizable con retiro lógico)
CREATE TABLE IF NOT EXISTS destinations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    description TEXT DEFAULT '',
    base_cost REAL NOT NULL CHECK (base_cost > 0),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1))
);

-- 3. Hito 2: Paquetes turísticos (Definición maestra de circuito e itinerario)
CREATE TABLE IF NOT EXISTS packages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT DEFAULT '',
    base_price REAL NOT NULL CHECK (base_price > 0),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1))
);

-- 4. Hito 2: Paradas del itinerario de cada paquete con orden de visita
CREATE TABLE IF NOT EXISTS package_destinations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    package_id INTEGER NOT NULL,
    destination_id INTEGER NOT NULL,
    visit_order INTEGER NOT NULL CHECK (visit_order >= 1),
    FOREIGN KEY (package_id) REFERENCES packages (id) ON DELETE CASCADE,
    FOREIGN KEY (destination_id) REFERENCES destinations (id) ON DELETE RESTRICT,
    UNIQUE (package_id, visit_order)
);

-- 5. Hito 2: Salidas programadas por fecha (cupos y precios independientes por fecha)
CREATE TABLE IF NOT EXISTS package_departures (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    package_id INTEGER NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    price REAL NOT NULL CHECK (price > 0),
    total_slots INTEGER NOT NULL CHECK (total_slots > 0),
    available_slots INTEGER NOT NULL CHECK (available_slots >= 0 AND available_slots <= total_slots),
    status TEXT NOT NULL DEFAULT 'abierta' CHECK (status IN ('abierta', 'cerrada', 'cancelada')),
    FOREIGN KEY (package_id) REFERENCES packages (id) ON DELETE RESTRICT,
    CHECK (end_date >= start_date)
);

-- 6. Hito 3: Reservas realizadas por clientes (con snapshot histórico de condiciones)
CREATE TABLE IF NOT EXISTS reservations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    departure_id INTEGER NOT NULL,
    responsible_user_id INTEGER,
    reservation_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    passenger_count INTEGER NOT NULL CHECK (passenger_count >= 1),
    unit_price_snapshot REAL NOT NULL CHECK (unit_price_snapshot > 0),
    total_paid REAL NOT NULL CHECK (total_paid >= 0),
    itinerary_snapshot TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'confirmada' CHECK (status IN ('pendiente', 'confirmada', 'en_curso', 'finalizada', 'cancelada')),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT,
    FOREIGN KEY (departure_id) REFERENCES package_departures (id) ON DELETE RESTRICT,
    FOREIGN KEY (responsible_user_id) REFERENCES users (id) ON DELETE SET NULL
);

-- 7. Hito 3: Pasajeros asociados a cada reserva (1 reserva -> 1..N pasajeros)
CREATE TABLE IF NOT EXISTS reservation_passengers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    reservation_id INTEGER NOT NULL,
    full_name TEXT NOT NULL,
    document_id TEXT NOT NULL,
    travel_status TEXT NOT NULL DEFAULT 'pendiente' CHECK (travel_status IN ('pendiente', 'viajando', 'finalizado', 'cancelado')),
    FOREIGN KEY (reservation_id) REFERENCES reservations (id) ON DELETE CASCADE
);

-- 8. Hito 3: Seguimiento del avance por etapa del viaje y pasajero
CREATE TABLE IF NOT EXISTS trip_progress (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    reservation_id INTEGER NOT NULL,
    passenger_id INTEGER NOT NULL,
    package_destination_id INTEGER NOT NULL,
    stage_status TEXT NOT NULL DEFAULT 'pendiente' CHECK (stage_status IN ('pendiente', 'en_curso', 'completada')),
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_by_user_id INTEGER NOT NULL,
    notes TEXT DEFAULT '',
    FOREIGN KEY (reservation_id) REFERENCES reservations (id) ON DELETE CASCADE,
    FOREIGN KEY (passenger_id) REFERENCES reservation_passengers (id) ON DELETE CASCADE,
    FOREIGN KEY (package_destination_id) REFERENCES package_destinations (id) ON DELETE RESTRICT,
    FOREIGN KEY (updated_by_user_id) REFERENCES users (id) ON DELETE RESTRICT,
    UNIQUE (passenger_id, package_destination_id)
);

-- Índices para consultas frecuentes de disponibilidad e historial
CREATE INDEX IF NOT EXISTS idx_departures_package_dates ON package_departures (package_id, start_date, end_date);
CREATE INDEX IF NOT EXISTS idx_reservations_user ON reservations (user_id, status);
CREATE INDEX IF NOT EXISTS idx_passengers_status ON reservation_passengers (travel_status);
CREATE INDEX IF NOT EXISTS idx_progress_passenger ON trip_progress (passenger_id, stage_status);
