-- ==============================================================================
-- MODELO FÍSICO v2 - MySQL / MariaDB
-- Sistema: Viajes Aventura (TI3021 - Sprint 2)
-- Cubre los 3 Hitos: Destinos, Paquetes/Salidas e Itinerario, Reservas/Avance
-- ==============================================================================

CREATE DATABASE IF NOT EXISTS viajes_aventura
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE viajes_aventura;

-- 1. Usuarios del sistema (Administradores, Operadores y Clientes)
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('admin', 'cliente', 'operador') NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 2. Hito 1: Destinos turísticos (Tabla maestra reutilizable con retiro lógico)
CREATE TABLE IF NOT EXISTS destinations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(120) NOT NULL UNIQUE,
    description TEXT,
    base_cost DECIMAL(10,2) NOT NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    CONSTRAINT chk_dest_cost CHECK (base_cost > 0),
    CONSTRAINT chk_dest_active CHECK (is_active IN (0, 1))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 3. Hito 2: Paquetes turísticos (Definición maestra de circuito e itinerario)
CREATE TABLE IF NOT EXISTS packages (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    description TEXT,
    base_price DECIMAL(10,2) NOT NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    CONSTRAINT chk_pkg_price CHECK (base_price > 0),
    CONSTRAINT chk_pkg_active CHECK (is_active IN (0, 1))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 4. Hito 2: Paradas del itinerario de cada paquete con orden de visita
CREATE TABLE IF NOT EXISTS package_destinations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    package_id INT NOT NULL,
    destination_id INT NOT NULL,
    visit_order INT NOT NULL,
    CONSTRAINT fk_pd_package FOREIGN KEY (package_id) REFERENCES packages (id) ON DELETE CASCADE,
    CONSTRAINT fk_pd_destination FOREIGN KEY (destination_id) REFERENCES destinations (id) ON DELETE RESTRICT,
    CONSTRAINT chk_pd_order CHECK (visit_order >= 1),
    CONSTRAINT uq_pd_package_order UNIQUE (package_id, visit_order)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 5. Hito 2: Salidas programadas por fecha (cupos y precios independientes por fecha)
CREATE TABLE IF NOT EXISTS package_departures (
    id INT AUTO_INCREMENT PRIMARY KEY,
    package_id INT NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    price DECIMAL(10,2) NOT NULL,
    total_slots INT NOT NULL,
    available_slots INT NOT NULL,
    status ENUM('abierta', 'cerrada', 'cancelada') NOT NULL DEFAULT 'abierta',
    CONSTRAINT fk_dep_package FOREIGN KEY (package_id) REFERENCES packages (id) ON DELETE RESTRICT,
    CONSTRAINT chk_dep_dates CHECK (end_date >= start_date),
    CONSTRAINT chk_dep_price CHECK (price > 0),
    CONSTRAINT chk_dep_slots CHECK (total_slots > 0 AND available_slots >= 0 AND available_slots <= total_slots)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 6. Hito 3: Reservas realizadas por clientes (con snapshot histórico de condiciones)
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
    status ENUM('pendiente', 'confirmada', 'en_curso', 'finalizada', 'cancelada') NOT NULL DEFAULT 'confirmada',
    CONSTRAINT fk_res_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT,
    CONSTRAINT fk_res_departure FOREIGN KEY (departure_id) REFERENCES package_departures (id) ON DELETE RESTRICT,
    CONSTRAINT fk_res_responsible FOREIGN KEY (responsible_user_id) REFERENCES users (id) ON DELETE SET NULL,
    CONSTRAINT chk_res_pax CHECK (passenger_count >= 1),
    CONSTRAINT chk_res_unit_price CHECK (unit_price_snapshot > 0),
    CONSTRAINT chk_res_total CHECK (total_paid >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 7. Hito 3: Pasajeros asociados a cada reserva (1 reserva -> 1..N pasajeros)
CREATE TABLE IF NOT EXISTS reservation_passengers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    reservation_id INT NOT NULL,
    full_name VARCHAR(120) NOT NULL,
    document_id VARCHAR(30) NOT NULL,
    travel_status ENUM('pendiente', 'viajando', 'finalizado', 'cancelado') NOT NULL DEFAULT 'pendiente',
    CONSTRAINT fk_rp_reservation FOREIGN KEY (reservation_id) REFERENCES reservations (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 8. Hito 3: Seguimiento del avance por etapa del viaje y pasajero
CREATE TABLE IF NOT EXISTS trip_progress (
    id INT AUTO_INCREMENT PRIMARY KEY,
    reservation_id INT NOT NULL,
    passenger_id INT NOT NULL,
    package_destination_id INT NOT NULL,
    stage_status ENUM('pendiente', 'en_curso', 'completada') NOT NULL DEFAULT 'pendiente',
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_by_user_id INT NOT NULL,
    notes TEXT,
    CONSTRAINT fk_tp_reservation FOREIGN KEY (reservation_id) REFERENCES reservations (id) ON DELETE CASCADE,
    CONSTRAINT fk_tp_passenger FOREIGN KEY (passenger_id) REFERENCES reservation_passengers (id) ON DELETE CASCADE,
    CONSTRAINT fk_tp_pkg_dest FOREIGN KEY (package_destination_id) REFERENCES package_destinations (id) ON DELETE RESTRICT,
    CONSTRAINT fk_tp_updated_by FOREIGN KEY (updated_by_user_id) REFERENCES users (id) ON DELETE RESTRICT,
    CONSTRAINT uq_tp_pax_stage UNIQUE (passenger_id, package_destination_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Índices para consultas frecuentes de disponibilidad e historial
CREATE INDEX idx_departures_package_dates ON package_departures (package_id, start_date, end_date);
CREATE INDEX idx_reservations_user ON reservations (user_id, status);
CREATE INDEX idx_passengers_status ON reservation_passengers (travel_status);
CREATE INDEX idx_progress_passenger ON trip_progress (passenger_id, stage_status);
