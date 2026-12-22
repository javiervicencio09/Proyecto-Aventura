-- ==============================================================================
-- PHYSICAL DATABASE MODEL v2 - SQLite
-- System: Viajes Aventura (TI3021 - Unit 4)
-- Convention: SQL and identifiers in English; roles 'admin', 'assistant', 'client'
-- ==============================================================================

PRAGMA foreign_keys = ON;

-- 1. System Users (Administrators and Clients)
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('admin', 'assistant', 'client')),
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 2. Milestone 1: Tourist Destinations (Reusable master table with logical retirement)
CREATE TABLE IF NOT EXISTS destinations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    country TEXT NOT NULL,
    description TEXT DEFAULT '',
    base_cost REAL NOT NULL CHECK (base_cost > 0),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1))
);

-- 3. Milestone 2: Travel Packages (Circuit definition)
CREATE TABLE IF NOT EXISTS packages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT DEFAULT '',
    base_price REAL NOT NULL CHECK (base_price > 0),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1))
);

-- 4. Milestone 2: Ordered Itinerary Stops per Package
CREATE TABLE IF NOT EXISTS package_destinations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    package_id INTEGER NOT NULL,
    destination_id INTEGER NOT NULL,
    visit_order INTEGER NOT NULL CHECK (visit_order >= 1),
    FOREIGN KEY (package_id) REFERENCES packages (id) ON DELETE CASCADE,
    FOREIGN KEY (destination_id) REFERENCES destinations (id) ON DELETE RESTRICT,
    UNIQUE (package_id, visit_order),
    UNIQUE (package_id, destination_id)
);

-- 5. Milestone 2: Scheduled Package Departures (Independent dates, prices, and slots)
CREATE TABLE IF NOT EXISTS package_departures (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    package_id INTEGER NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    price REAL NOT NULL CHECK (price > 0),
    total_slots INTEGER NOT NULL CHECK (total_slots > 0),
    available_slots INTEGER NOT NULL CHECK (available_slots >= 0 AND available_slots <= total_slots),
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'closed', 'completed', 'cancelled')),
    FOREIGN KEY (package_id) REFERENCES packages (id) ON DELETE RESTRICT,
    CHECK (end_date >= start_date)
);

-- 6. Milestone 3: Reservations (Preserves contracted price and itinerary snapshot)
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
    status TEXT NOT NULL DEFAULT 'confirmed' CHECK (status IN ('pending', 'confirmed', 'in_progress', 'completed', 'cancelled')),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT,
    FOREIGN KEY (departure_id) REFERENCES package_departures (id) ON DELETE RESTRICT,
    FOREIGN KEY (responsible_user_id) REFERENCES users (id) ON DELETE SET NULL
);

-- 7. Milestone 3: Passengers Associated with Each Reservation (1..N)
CREATE TABLE IF NOT EXISTS reservation_passengers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    reservation_id INTEGER NOT NULL,
    full_name TEXT NOT NULL,
    document_id TEXT NOT NULL,
    travel_status TEXT NOT NULL DEFAULT 'pending' CHECK (travel_status IN ('pending', 'traveling', 'completed', 'cancelled')),
    FOREIGN KEY (reservation_id) REFERENCES reservations (id) ON DELETE CASCADE
);

-- 8. Milestone 3: Stage-by-Stage Trip Progress per Passenger
CREATE TABLE IF NOT EXISTS trip_progress (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    reservation_id INTEGER NOT NULL,
    passenger_id INTEGER NOT NULL,
    package_destination_id INTEGER NOT NULL,
    stage_status TEXT NOT NULL DEFAULT 'pending' CHECK (stage_status IN ('pending', 'in_progress', 'completed')),
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_by_user_id INTEGER NOT NULL,
    notes TEXT DEFAULT '',
    FOREIGN KEY (reservation_id) REFERENCES reservations (id) ON DELETE CASCADE,
    FOREIGN KEY (passenger_id) REFERENCES reservation_passengers (id) ON DELETE CASCADE,
    FOREIGN KEY (package_destination_id) REFERENCES package_destinations (id) ON DELETE RESTRICT,
    FOREIGN KEY (updated_by_user_id) REFERENCES users (id) ON DELETE RESTRICT,
    UNIQUE (passenger_id, package_destination_id)
);

-- 9. Travel Assistant: Sequential Stage Tracking per Departure
CREATE TABLE IF NOT EXISTS departure_stages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    departure_id INTEGER NOT NULL,
    package_destination_id INTEGER NOT NULL,
    stage_status TEXT NOT NULL DEFAULT 'pending' CHECK (stage_status IN ('pending', 'in_progress', 'completed')),
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_by_user_id INTEGER,
    notes TEXT DEFAULT '',
    FOREIGN KEY (departure_id) REFERENCES package_departures (id) ON DELETE CASCADE,
    FOREIGN KEY (package_destination_id) REFERENCES package_destinations (id) ON DELETE RESTRICT,
    FOREIGN KEY (updated_by_user_id) REFERENCES users (id) ON DELETE SET NULL,
    UNIQUE (departure_id, package_destination_id)
);

-- 10. Travel Assistant: Audit Log of Stage Transitions and Trip Finalization
CREATE TABLE IF NOT EXISTS departure_stage_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    departure_id INTEGER NOT NULL,
    package_destination_id INTEGER,
    previous_status TEXT NOT NULL,
    new_status TEXT NOT NULL,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_by_user_id INTEGER NOT NULL,
    notes TEXT DEFAULT '',
    FOREIGN KEY (departure_id) REFERENCES package_departures (id) ON DELETE CASCADE,
    FOREIGN KEY (package_destination_id) REFERENCES package_destinations (id) ON DELETE RESTRICT,
    FOREIGN KEY (updated_by_user_id) REFERENCES users (id) ON DELETE RESTRICT
);

-- Indexes for frequent availability, history, and agency report queries
CREATE INDEX IF NOT EXISTS idx_departures_package_dates ON package_departures (package_id, start_date, end_date);
CREATE INDEX IF NOT EXISTS idx_reservations_user ON reservations (user_id, status);
CREATE INDEX IF NOT EXISTS idx_passengers_status ON reservation_passengers (travel_status);
CREATE INDEX IF NOT EXISTS idx_progress_passenger ON trip_progress (passenger_id, stage_status);
CREATE INDEX IF NOT EXISTS idx_dep_stages_departure ON departure_stages (departure_id, stage_status);
CREATE INDEX IF NOT EXISTS idx_dep_logs_departure ON departure_stage_logs (departure_id, updated_at);
