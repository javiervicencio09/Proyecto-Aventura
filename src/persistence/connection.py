"""
Database Connection Manager.
Persistence Layer.

Centralizes database connection handling for both SQLite and MySQL, reading
sensitive configuration exclusively from environment variables (.env).
"""
import os
import sqlite3
from pathlib import Path
from typing import Any
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")

try:
    import pymysql
    from pymysql.constants import CLIENT
    INTEGRITY_ERRORS = (sqlite3.IntegrityError, pymysql.err.IntegrityError)
    DATABASE_ERRORS = (sqlite3.Error, pymysql.MySQLError)
except ImportError:
    pymysql = None
    CLIENT = None
    INTEGRITY_ERRORS = (sqlite3.IntegrityError,)
    DATABASE_ERRORS = (sqlite3.Error,)


class DatabaseConnectionError(Exception):
    """Raised when a connection to the configured database engine cannot be established."""
    pass


def get_engine() -> str:
    """Returns the configured database engine ('sqlite' or 'mysql'). Defaults to 'sqlite'."""
    return os.getenv("DB_ENGINE", "sqlite").strip().lower()


def sql_placeholder() -> str:
    """
    Returns the parameterized SQL placeholder for the active connector:
    - '?' for SQLite
    - '%s' for PyMySQL
    """
    return "?" if get_engine() == "sqlite" else "%s"


def get_sqlite_path() -> str:
    """Computes the absolute path to the SQLite database file inside the project root."""
    db_name = os.getenv("DB_NAME", "viajes_aventura.db").strip()
    path = Path(db_name)
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    return str(path)


def open_connection() -> Any:
    """Opens and returns a new database connection for the configured engine."""
    engine = get_engine()

    if engine == "sqlite":
        try:
            conn = sqlite3.connect(get_sqlite_path())
            conn.execute("PRAGMA foreign_keys = ON;")
            conn.row_factory = sqlite3.Row
            return conn
        except sqlite3.Error as exc:
            raise DatabaseConnectionError(f"No se pudo conectar a la base de datos SQLite: {exc}")

    if engine == "mysql":
        if pymysql is None:
            raise DatabaseConnectionError(
                "El paquete 'PyMySQL' no está instalado. Ejecute 'pip install PyMySQL' o use DB_ENGINE=sqlite."
            )
        host = os.getenv("DB_HOST", "localhost")
        port = int(os.getenv("DB_PORT", "3306"))
        user = os.getenv("DB_USER", "root")
        password = os.getenv("DB_PASSWORD", "")
        db_name = os.getenv("DB_NAME", "viajes_aventura")
        try:
            return pymysql.connect(
                host=host,
                port=port,
                user=user,
                password=password,
                database=db_name,
                cursorclass=pymysql.cursors.DictCursor,
                autocommit=False,
                client_flag=CLIENT.MULTI_STATEMENTS if CLIENT else 0,
            )
        except pymysql.MySQLError as exc:
            raise DatabaseConnectionError(f"No se pudo conectar a MySQL ({host}:{port}): {exc}")

    raise DatabaseConnectionError(
        f"Motor de base de datos no reconocido: '{engine}'. Configure 'sqlite' o 'mysql' en su archivo .env."
    )


def close_connection(conn: Any) -> None:
    """Safely closes an open database connection."""
    if conn is not None:
        try:
            conn.close()
        except Exception:
            pass
