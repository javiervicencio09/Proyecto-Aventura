-- ==============================================================================
-- PHYSICAL DATABASE MODEL v2 - MySQL / MariaDB
-- System: Viajes Aventura (TI3021 - Unit 4)
-- Convention: SQL and identifiers in English; roles 'admin', 'assistant', 'client'
-- ==============================================================================

CREATE DATABASE IF NOT EXISTS viajes_aventura
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE viajes_aventura;

-- 1. System Users (Administrators and Clients)
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('admin', 'assistant', 'client') NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 2. Milestone 1: Tourist Destinations (Reusable master table with logical retirement)
CREATE TABLE IF NOT EXISTS destinations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(120) NOT NULL UNIQUE,
    country VARCHAR(80) NOT NULL,
    description TEXT,
    base_cost DECIMAL(10,2) NOT NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    CONSTRAINT chk_dest_cost CHECK (base_cost > 0),
    CONSTRAINT chk_dest_active CHECK (is_active IN (0, 1))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 3. Milestone 2: Travel Packages (Circuit definition)
CREATE TABLE IF NOT EXISTS packages (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    description TEXT,
    base_price DECIMAL(10,2) NOT NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    CONSTRAINT chk_pkg_price CHECK (base_price > 0),
    CONSTRAINT chk_pkg_active CHECK (is_active IN (0, 1))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 4. Milestone 2: Ordered Itinerary Stops per Package
CREATE TABLE IF NOT EXISTS package_destinations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    package_id INT NOT NULL,
    destination_id INT NOT NULL,
    visit_order INT NOT NULL,
    CONSTRAINT fk_pd_package FOREIGN KEY (package_id) REFERENCES packages (id) ON DELETE CASCADE,
    CONSTRAINT fk_pd_destination FOREIGN KEY (destination_id) REFERENCES destinations (id) ON DELETE RESTRICT,
    CONSTRAINT chk_pd_order CHECK (visit_order >= 1),
    CONSTRAINT uq_pd_package_order UNIQUE (package_id, visit_order),
    CONSTRAINT uq_pd_package_dest UNIQUE (package_id, destination_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 5. Milestone 2: Scheduled Package Departures (Independent dates, prices, and slots)
CREATE TABLE IF NOT EXISTS package_departures (
    id INT AUTO_INCREMENT PRIMARY KEY,
    package_id INT NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    price DECIMAL(10,2) NOT NULL,
    total_slots INT NOT NULL,
    available_slots INT NOT NULL,
    status ENUM('open', 'closed', 'completed', 'cancelled') NOT NULL DEFAULT 'open',
    INDEX idx_departures_package_dates (package_id, start_date, end_date),
    CONSTRAINT fk_dep_package FOREIGN KEY (package_id) REFERENCES packages (id) ON DELETE RESTRICT,
    CONSTRAINT chk_dep_dates CHECK (end_date >= start_date),
    CONSTRAINT chk_dep_price CHECK (price > 0),
    CONSTRAINT chk_dep_slots CHECK (total_slots > 0 AND available_slots >= 0 AND available_slots <= total_slots)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 6. Milestone 3: Reservations (Preserves contracted price and itinerary snapshot)
CREATE TABLE IF NOT EXISTS reservations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    departure_id INT NOT NULL,
    responsible_user_id INT NULL,
    reservation_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    passenger_count INT NOT NULL,
    unit_price_snapshot DECIMAL(10,2) NOT NULL,
    total_paid DECIMAL(10,2) NOT NULL,
    itinerary_snapshot TEXT NOT NULL,
    status ENUM('pending', 'confirmed', 'in_progress', 'completed', 'cancelled') NOT NULL DEFAULT 'confirmed',
    INDEX idx_reservations_user (user_id, status),
    CONSTRAINT fk_res_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT,
    CONSTRAINT fk_res_departure FOREIGN KEY (departure_id) REFERENCES package_departures (id) ON DELETE RESTRICT,
    CONSTRAINT fk_res_responsible FOREIGN KEY (responsible_user_id) REFERENCES users (id) ON DELETE SET NULL,
    CONSTRAINT chk_res_pax CHECK (passenger_count >= 1),
    CONSTRAINT chk_res_unit_price CHECK (unit_price_snapshot > 0),
    CONSTRAINT chk_res_total CHECK (total_paid >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 7. Milestone 3: Passengers Associated with Each Reservation (1..N)
CREATE TABLE IF NOT EXISTS reservation_passengers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    reservation_id INT NOT NULL,
    full_name VARCHAR(120) NOT NULL,
    document_id VARCHAR(30) NOT NULL,
    travel_status ENUM('pending', 'traveling', 'completed', 'cancelled') NOT NULL DEFAULT 'pending',
    INDEX idx_passengers_status (travel_status),
    CONSTRAINT fk_rp_reservation FOREIGN KEY (reservation_id) REFERENCES reservations (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 8. Milestone 3: Stage-by-Stage Trip Progress per Passenger
CREATE TABLE IF NOT EXISTS trip_progress (
    id INT AUTO_INCREMENT PRIMARY KEY,
    reservation_id INT NOT NULL,
    passenger_id INT NOT NULL,
    package_destination_id INT NOT NULL,
    stage_status ENUM('pending', 'in_progress', 'completed') NOT NULL DEFAULT 'pending',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_by_user_id INT NOT NULL,
    notes TEXT,
    INDEX idx_progress_passenger (passenger_id, stage_status),
    CONSTRAINT fk_tp_reservation FOREIGN KEY (reservation_id) REFERENCES reservations (id) ON DELETE CASCADE,
    CONSTRAINT fk_tp_passenger FOREIGN KEY (passenger_id) REFERENCES reservation_passengers (id) ON DELETE CASCADE,
    CONSTRAINT fk_tp_pkg_dest FOREIGN KEY (package_destination_id) REFERENCES package_destinations (id) ON DELETE RESTRICT,
    CONSTRAINT fk_tp_updated_by FOREIGN KEY (updated_by_user_id) REFERENCES users (id) ON DELETE RESTRICT,
    CONSTRAINT uq_tp_pax_stage UNIQUE (passenger_id, package_destination_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 9. Travel Assistant: Sequential Stage Tracking per Departure
CREATE TABLE IF NOT EXISTS departure_stages (
    id INT AUTO_INCREMENT PRIMARY KEY,
    departure_id INT NOT NULL,
    package_destination_id INT NOT NULL,
    stage_status ENUM('pending', 'in_progress', 'completed') NOT NULL DEFAULT 'pending',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_by_user_id INT NULL,
    notes TEXT,
    INDEX idx_dep_stages_departure (departure_id, stage_status),
    CONSTRAINT fk_ds_departure FOREIGN KEY (departure_id) REFERENCES package_departures (id) ON DELETE CASCADE,
    CONSTRAINT fk_ds_pkg_dest FOREIGN KEY (package_destination_id) REFERENCES package_destinations (id) ON DELETE RESTRICT,
    CONSTRAINT fk_ds_updated_by FOREIGN KEY (updated_by_user_id) REFERENCES users (id) ON DELETE SET NULL,
    CONSTRAINT uq_ds_dep_dest UNIQUE (departure_id, package_destination_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 10. Travel Assistant: Audit Log of Stage Transitions and Trip Finalization
CREATE TABLE IF NOT EXISTS departure_stage_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    departure_id INT NOT NULL,
    package_destination_id INT NULL,
    previous_status VARCHAR(30) NOT NULL,
    new_status VARCHAR(30) NOT NULL,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_by_user_id INT NOT NULL,
    notes TEXT,
    INDEX idx_dep_logs_departure (departure_id, updated_at),
    CONSTRAINT fk_dsl_departure FOREIGN KEY (departure_id) REFERENCES package_departures (id) ON DELETE CASCADE,
    CONSTRAINT fk_dsl_pkg_dest FOREIGN KEY (package_destination_id) REFERENCES package_destinations (id) ON DELETE RESTRICT,
    CONSTRAINT fk_dsl_updated_by FOREIGN KEY (updated_by_user_id) REFERENCES users (id) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
