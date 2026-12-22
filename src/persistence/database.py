from datetime import datetime
from typing import Any, List
from ..domain.security import hash_password
from .connection import (
    DATABASE_ERRORS,
    close_connection,
    get_engine,
    open_connection,
    sql_placeholder,
)

def _table_exists(cursor: Any, engine: str, table_name: str) -> bool:
    if engine == "sqlite":
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name=?;",
            (table_name,),
        )
        return cursor.fetchone() is not None
    cursor.execute("SHOW TABLES LIKE %s;", (table_name,))
    return cursor.fetchone() is not None

def _table_columns(cursor: Any, engine: str, table_name: str) -> List[str]:
    if engine == "sqlite":
        cursor.execute(f"PRAGMA table_info({table_name});")
        return [row["name"] if isinstance(row, dict) else row[1] for row in cursor.fetchall()]
    cursor.execute(f"SHOW COLUMNS FROM {table_name};")
    return [row["Field"] if isinstance(row, dict) else row[0] for row in cursor.fetchall()]

def _needs_legacy_schema_reset(cursor: Any, engine: str) -> bool:
    """
    Detects legacy v1 or legacy Spanish-enum schemas (missing 'country' in destinations
    or lacking the English ('admin', 'client') role check) so the v2 English
    schema can be cleanly initialized.
    """
    if not _table_exists(cursor, engine, "users"):
        return False
    if not _table_exists(cursor, engine, "package_departures"):
        return True
    if _table_exists(cursor, engine, "destinations"):
        if "country" not in _table_columns(cursor, engine, "destinations"):
            return True
    if engine == "sqlite":
        cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='users';")
        row = cursor.fetchone()
        ddl = (row["sql"] if isinstance(row, dict) else row[0]) if row else ""
        if "'client'" not in ddl or "'assistant'" not in ddl:
            return True
        cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='package_departures';")
        row_dep = cursor.fetchone()
        ddl_dep = (row_dep["sql"] if isinstance(row_dep, dict) else row_dep[0]) if row_dep else ""
        if "'completed'" not in ddl_dep:
            return True
    return False

def _migrate_mysql_enums(cursor: Any) -> None:
    if _table_exists(cursor, "mysql", "users"):
        cursor.execute("SHOW COLUMNS FROM users LIKE 'role';")
        col = cursor.fetchone()
        col_type = (col["Type"] if isinstance(col, dict) else col[1]) if col else ""
        if "'assistant'" not in str(col_type):
            cursor.execute("ALTER TABLE users MODIFY COLUMN role ENUM('admin', 'assistant', 'client') NOT NULL;")
    if _table_exists(cursor, "mysql", "package_departures"):
        cursor.execute("SHOW COLUMNS FROM package_departures LIKE 'status';")
        col = cursor.fetchone()
        col_type = (col["Type"] if isinstance(col, dict) else col[1]) if col else ""
        if "'completed'" not in str(col_type):
            cursor.execute(
                "ALTER TABLE package_departures MODIFY COLUMN status ENUM('open', 'closed', 'completed', 'cancelled') NOT NULL DEFAULT 'open';"
            )

def _drop_all_tables(cursor: Any, engine: str) -> None:
    if engine == "sqlite":
        cursor.execute("PRAGMA foreign_keys = OFF;")
    else:
        cursor.execute("SET FOREIGN_KEY_CHECKS = 0;")

    for table in (
        "departure_stage_logs",
        "departure_stages",
        "trip_progress",
        "reservation_passengers",
        "reservations",
        "package_departures",
        "package_destinations",
        "packages",
        "destinations",
        "users",
    ):
        cursor.execute(f"DROP TABLE IF EXISTS {table};")

    if engine == "sqlite":
        cursor.execute("PRAGMA foreign_keys = ON;")
    else:
        cursor.execute("SET FOREIGN_KEY_CHECKS = 1;")

def initialize_database() -> None:
    """Creates all 8 relational tables, constraints, and indexes in SQLite or MySQL."""
    engine = get_engine()
    conn = open_connection()
    cursor = conn.cursor()

    try:
        if _needs_legacy_schema_reset(cursor, engine):
            _drop_all_tables(cursor, engine)

        if engine == "sqlite":
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    full_name TEXT NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL CHECK (role IN ('admin', 'assistant', 'client')),
                    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS destinations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    country TEXT NOT NULL,
                    description TEXT DEFAULT '',
                    base_cost REAL NOT NULL CHECK (base_cost > 0),
                    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1))
                );
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS packages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    description TEXT DEFAULT '',
                    base_price REAL NOT NULL CHECK (base_price > 0),
                    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1))
                );
            """)

            cursor.execute("""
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
            """)

            cursor.execute("""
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
            """)

            cursor.execute("""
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
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS reservation_passengers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    reservation_id INTEGER NOT NULL,
                    full_name TEXT NOT NULL,
                    document_id TEXT NOT NULL,
                    travel_status TEXT NOT NULL DEFAULT 'pending' CHECK (travel_status IN ('pending', 'traveling', 'completed', 'cancelled')),
                    FOREIGN KEY (reservation_id) REFERENCES reservations (id) ON DELETE CASCADE
                );
            """)

            cursor.execute("""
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
            """)

            cursor.execute("""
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
            """)

            cursor.execute("""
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
            """)

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_departures_package_dates ON package_departures (package_id, start_date, end_date);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_reservations_user ON reservations (user_id, status);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_passengers_status ON reservation_passengers (travel_status);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_progress_passenger ON trip_progress (passenger_id, stage_status);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_dep_stages_departure ON departure_stages (departure_id, stage_status);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_dep_logs_departure ON departure_stage_logs (departure_id, updated_at);")

        else:
            _migrate_mysql_enums(cursor)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    full_name VARCHAR(120) NOT NULL,
                    email VARCHAR(150) NOT NULL UNIQUE,
                    password_hash VARCHAR(255) NOT NULL,
                    role ENUM('admin', 'assistant', 'client') NOT NULL,
                    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)

            cursor.execute("""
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
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS packages (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(120) NOT NULL,
                    description TEXT,
                    base_price DECIMAL(10,2) NOT NULL,
                    is_active TINYINT(1) NOT NULL DEFAULT 1,
                    CONSTRAINT chk_pkg_price CHECK (base_price > 0),
                    CONSTRAINT chk_pkg_active CHECK (is_active IN (0, 1))
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)

            cursor.execute("""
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
            """)

            cursor.execute("""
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
            """)

            cursor.execute("""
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
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS reservation_passengers (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    reservation_id INT NOT NULL,
                    full_name VARCHAR(120) NOT NULL,
                    document_id VARCHAR(30) NOT NULL,
                    travel_status ENUM('pending', 'traveling', 'completed', 'cancelled') NOT NULL DEFAULT 'pending',
                    INDEX idx_passengers_status (travel_status),
                    CONSTRAINT fk_rp_reservation FOREIGN KEY (reservation_id) REFERENCES reservations (id) ON DELETE CASCADE
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)

            cursor.execute("""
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
            """)

            cursor.execute("""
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
            """)

            cursor.execute("""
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
            """)

        conn.commit()
    except DATABASE_ERRORS:
        conn.rollback()
        raise
    finally:
        cursor.close()
        close_connection(conn)

def seed_initial_data() -> None:
    """
    Populates initial demonstration data aligned with the Viajes Aventura case study
    (Santiago, Mendoza, Buenos Aires, Patagonia, Atacama) if the database is empty.
    """
    ph = sql_placeholder()
    conn = open_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("SELECT COUNT(*) AS total FROM users")
        row_u = cursor.fetchone()
        user_count = row_u["total"] if isinstance(row_u, dict) else row_u[0]

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        sql_user = f"""
            INSERT INTO users (full_name, email, password_hash, role, created_at)
            VALUES ({ph}, {ph}, {ph}, {ph}, {ph})
        """
        if user_count == 0:
            seed_users = [
                ("Administrador General", "admin@aventura.cl", hash_password("Admin1234!"), "admin", now_str),
                ("Asistente de Viajes", "asistente@aventura.cl", hash_password("Asistente1234!"), "assistant", now_str),
                ("Ana Martínez", "cliente@aventura.cl", hash_password("Cliente1234!"), "client", now_str),
                ("Pedro Gómez", "pedro@aventura.cl", hash_password("Cliente1234!"), "client", now_str),
            ]
            for user_tuple in seed_users:
                cursor.execute(sql_user, user_tuple)
        else:
            cursor.execute(f"SELECT id FROM users WHERE email = {ph} LIMIT 1", ("asistente@aventura.cl",))
            if cursor.fetchone() is None:
                cursor.execute(
                    sql_user,
                    ("Asistente de Viajes", "asistente@aventura.cl", hash_password("Asistente1234!"), "assistant", now_str),
                )

        cursor.execute("SELECT COUNT(*) AS total FROM destinations")
        row_d = cursor.fetchone()
        dest_count = row_d["total"] if isinstance(row_d, dict) else row_d[0]

        if dest_count == 0:
            seed_destinations = [
                ("Santiago", "Chile", "Capital cordillerana, centro histórico y barrios culturales.", 120000.0, 1),
                ("Mendoza", "Argentina", "Ruta del vino y miradores de la Cordillera de los Andes.", 180000.0, 1),
                ("Buenos Aires", "Argentina", "Ciudad cosmopolita de tango, arquitectura y gastronomía.", 220000.0, 1),
                ("Torres del Paine", "Chile", "Parque nacional patagónico con glaciares, lagos y senderos.", 450000.0, 1),
                ("San Pedro de Atacama", "Chile", "Oasis altiplánico con géiseres, salares y Valle de la Luna.", 280000.0, 1),
            ]
            sql_dest = f"""
                INSERT INTO destinations (name, country, description, base_cost, is_active)
                VALUES ({ph}, {ph}, {ph}, {ph}, {ph})
            """
            for dest_tuple in seed_destinations:
                cursor.execute(sql_dest, dest_tuple)

        cursor.execute("SELECT COUNT(*) AS total FROM packages")
        row_p = cursor.fetchone()
        pkg_count = row_p["total"] if isinstance(row_p, dict) else row_p[0]

        if pkg_count == 0:
            cursor.execute("SELECT id, name, base_cost FROM destinations WHERE is_active = 1 ORDER BY id ASC")
            dest_rows = [dict(r) for r in cursor.fetchall()]

            if len(dest_rows) >= 3:
                d_scl, d_mdz, d_bue = dest_rows[0], dest_rows[1], dest_rows[2]
                base_p1 = float(d_scl["base_cost"]) + float(d_mdz["base_cost"]) + float(d_bue["base_cost"])

                sql_pkg = f"""
                    INSERT INTO packages (name, description, base_price, is_active)
                    VALUES ({ph}, {ph}, {ph}, 1)
                """
                cursor.execute(
                    sql_pkg,
                    ("Travesía Andina y Río de la Plata", "Circuito internacional Santiago -> Mendoza -> Buenos Aires.", base_p1),
                )
                pkg1_id = cursor.lastrowid

                sql_pd = f"""
                    INSERT INTO package_destinations (package_id, destination_id, visit_order)
                    VALUES ({ph}, {ph}, {ph})
                """
                cursor.execute(sql_pd, (pkg1_id, d_scl["id"], 1))
                cursor.execute(sql_pd, (pkg1_id, d_mdz["id"], 2))
                cursor.execute(sql_pd, (pkg1_id, d_bue["id"], 3))

                sql_dep = f"""
                    INSERT INTO package_departures (package_id, start_date, end_date, price, total_slots, available_slots, status)
                    VALUES ({ph}, {ph}, {ph}, {ph}, {ph}, {ph}, 'open')
                """
                cursor.execute(sql_dep, (pkg1_id, "2026-12-20", "2026-12-27", base_p1, 3, 3))
                cursor.execute(sql_dep, (pkg1_id, "2027-01-15", "2027-01-22", base_p1 + 40000.0, 10, 10))

            if len(dest_rows) >= 5:
                d_tdp, d_spa = dest_rows[3], dest_rows[4]
                base_p2 = float(d_spa["base_cost"]) + float(d_tdp["base_cost"])
                cursor.execute(
                    sql_pkg,
                    (" contrastes Extremos de Chile".strip().capitalize(), "Desde el desierto de Atacama hasta los glaciares de Patagonia.", base_p2),
                )
                pkg2_id = cursor.lastrowid
                cursor.execute(sql_pd, (pkg2_id, d_spa["id"], 1))
                cursor.execute(sql_pd, (pkg2_id, d_tdp["id"], 2))
                cursor.execute(sql_dep, (pkg2_id, "2027-02-01", "2027-02-10", base_p2, 8, 8))

        cursor.execute(
            """
            SELECT dep.id AS departure_id, pd.id AS package_destination_id
            FROM package_departures dep
            INNER JOIN package_destinations pd ON dep.package_id = pd.package_id
            LEFT JOIN departure_stages ds
                ON ds.departure_id = dep.id AND ds.package_destination_id = pd.id
            WHERE ds.id IS NULL
            ORDER BY dep.id ASC, pd.visit_order ASC
            """
        )
        missing_stages = [dict(r) for r in cursor.fetchall()]
        for st in missing_stages:
            cursor.execute(
                f"""
                INSERT INTO departure_stages (departure_id, package_destination_id, stage_status, updated_at, notes)
                VALUES ({ph}, {ph}, 'pending', {ph}, '')
                """,
                (st["departure_id"], st["package_destination_id"], now_str),
            )

        conn.commit()
    except DATABASE_ERRORS:
        conn.rollback()
        raise
    finally:
        cursor.close()
        close_connection(conn)
