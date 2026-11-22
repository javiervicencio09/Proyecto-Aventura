"""
Módulo de Inicialización del Esquema y Semilla de Datos.
Pertenece a la Capa de Persistencia.

Crea las tablas según el modelo relacional (ERD de Viajes Aventura):
- users
- destinations
- packages
- package_destinations
- reservations
"""
from datetime import datetime
from .conexion import abrir_conexion, cerrar_conexion, obtener_motor, marcador_sql, ERRORES_BD


def inicializar_base_datos() -> None:
    """
    Crea las tablas en la base de datos si aún no existen.
    Compatible tanto con SQLite como con MySQL.
    """
    motor = obtener_motor()
    conn = abrir_conexion()
    cursor = conn.cursor()

    try:
        if motor == "sqlite":
            # Tablas en sintaxis SQLite
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    full_name TEXT NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL CHECK (role IN ('admin', 'cliente', 'operador')),
                    created_at DATETIME NOT NULL
                );
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS destinations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    base_cost REAL NOT NULL,
                    is_active INTEGER NOT NULL DEFAULT 1
                );
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS packages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    start_date DATE NOT NULL,
                    end_date DATE NOT NULL,
                    total_cost REAL NOT NULL,
                    available_slots INTEGER NOT NULL
                );
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS package_destinations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    package_id INTEGER NOT NULL,
                    destination_id INTEGER NOT NULL,
                    FOREIGN KEY (package_id) REFERENCES packages (id) ON DELETE CASCADE,
                    FOREIGN KEY (destination_id) REFERENCES destinations (id) ON DELETE CASCADE
                );
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS reservations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    package_id INTEGER NOT NULL,
                    reservation_date DATETIME NOT NULL,
                    status TEXT NOT NULL,
                    total_paid REAL NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT,
                    FOREIGN KEY (package_id) REFERENCES packages (id) ON DELETE RESTRICT
                );
            """)

        else:
            # Tablas en sintaxis MySQL
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    full_name VARCHAR(150) NOT NULL,
                    email VARCHAR(150) UNIQUE NOT NULL,
                    password_hash VARCHAR(255) NOT NULL,
                    role ENUM('admin', 'cliente', 'operador') NOT NULL,
                    created_at DATETIME NOT NULL
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS destinations (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(150) NOT NULL,
                    base_cost DECIMAL(10,2) NOT NULL,
                    is_active TINYINT(1) NOT NULL DEFAULT 1
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS packages (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(150) NOT NULL,
                    start_date DATE NOT NULL,
                    end_date DATE NOT NULL,
                    total_cost DECIMAL(10,2) NOT NULL,
                    available_slots INT NOT NULL
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS package_destinations (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    package_id INT NOT NULL,
                    destination_id INT NOT NULL,
                    FOREIGN KEY (package_id) REFERENCES packages (id) ON DELETE CASCADE,
                    FOREIGN KEY (destination_id) REFERENCES destinations (id) ON DELETE CASCADE
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS reservations (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT NOT NULL,
                    package_id INT NOT NULL,
                    reservation_date DATETIME NOT NULL,
                    status VARCHAR(50) NOT NULL,
                    total_paid DECIMAL(10,2) NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE RESTRICT,
                    FOREIGN KEY (package_id) REFERENCES packages (id) ON DELETE RESTRICT
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)

        conn.commit()
    except ERRORES_BD as e:
        if conn:
            conn.rollback()
        raise e
    finally:
        cursor.close()
        cerrar_conexion(conn)


def poblar_datos_semilla() -> None:
    """
    Inserta datos de prueba si la base de datos está vacía:
    - 1 usuario Administrador (admin@aventura.cl / Admin1234!)
    - 1 usuario Cliente (cliente@aventura.cl / Cliente1234!)
    - Destinos turísticos iniciales
    - Paquete turístico inicial con destinos vinculados
    """
    # Importación diferida para no generar dependencias circulares con lógica de negocio
    from ..logica_negocio.seguridad import hashear_password

    m = marcador_sql()
    conn = abrir_conexion()
    cursor = conn.cursor()

    try:
        # 1. Verificar si existen usuarios
        cursor.execute("SELECT COUNT(*) AS total FROM users")
        row = cursor.fetchone()
        total_usuarios = row["total"] if isinstance(row, dict) else row[0]

        if total_usuarios == 0:
            ahora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            # Inserción de usuarios iniciales con contraseña hasheada
            pass_admin = hashear_password("Admin1234!")
            pass_cliente = hashear_password("Cliente1234!")

            sql_user = f"""
                INSERT INTO users (full_name, email, password_hash, role, created_at)
                VALUES ({m}, {m}, {m}, {m}, {m})
            """
            cursor.execute(sql_user, ("Administrador General", "admin@aventura.cl", pass_admin, "admin", ahora))
            cursor.execute(sql_user, ("Carlos Turista", "cliente@aventura.cl", pass_cliente, "cliente", ahora))

        # 2. Verificar si existen destinos
        cursor.execute("SELECT COUNT(*) AS total FROM destinations")
        row_d = cursor.fetchone()
        total_destinos = row_d["total"] if isinstance(row_d, dict) else row_d[0]

        if total_destinos == 0:
            destinos = [
                ("Torres del Paine (Patagonia)", 450000.0, 1),
                ("San Pedro de Atacama (Desierto)", 280000.0, 1),
                ("Rapa Nui (Isla de Pascua)", 620000.0, 1),
                ("Carretera Austral (Aysén)", 390000.0, 1),
                ("Valparaíso Cultural y Costero", 120000.0, 1)
            ]
            sql_dest = f"INSERT INTO destinations (name, base_cost, is_active) VALUES ({m}, {m}, {m})"
            for d in destinos:
                cursor.execute(sql_dest, d)

        # 3. Verificar si existen paquetes turísticos
        cursor.execute("SELECT COUNT(*) AS total FROM packages")
        row_p = cursor.fetchone()
        total_paquetes = row_p["total"] if isinstance(row_p, dict) else row_p[0]

        if total_paquetes == 0:
            sql_paq = f"""
                INSERT INTO packages (name, start_date, end_date, total_cost, available_slots)
                VALUES ({m}, {m}, {m}, {m}, {m})
            """
            cursor.execute(sql_paq, ("Aventura Austral Clásica", "2026-12-01", "2026-12-10", 790000.0, 15))
            paquete_id = cursor.lastrowid

            # Asociar destinos 1 (Torres del Paine) y 4 (Carretera Austral)
            sql_pd = f"INSERT INTO package_destinations (package_id, destination_id) VALUES ({m}, {m})"
            cursor.execute(sql_pd, (paquete_id, 1))
            cursor.execute(sql_pd, (paquete_id, 4))

        conn.commit()
    except ERRORES_BD as e:
        if conn:
            conn.rollback()
        raise e
    finally:
        cursor.close()
        cerrar_conexion(conn)

