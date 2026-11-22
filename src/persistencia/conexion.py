"""
Módulo de Conexión a la Base de Datos.
Pertenece a la Capa de Persistencia.

Gestiona de manera centralizada la conexión a la base de datos (SQLite o MySQL),
obteniendo parámetros sensibles exclusivamente desde variables de entorno (.env).
"""
import os
import sqlite3
from pathlib import Path
from typing import Any
from dotenv import load_dotenv

# Carga de variables de entorno desde el archivo .env en la raíz del proyecto
load_dotenv()

# Carpeta raíz del proyecto (dos niveles sobre src/persistencia/)
RAIZ_PROYECTO = Path(__file__).resolve().parents[2]

# Soporte opcional para PyMySQL (para bases de datos MySQL / MariaDB)
try:
    import pymysql
    from pymysql.constants import CLIENT
    ERRORES_INTEGRIDAD = (sqlite3.IntegrityError, pymysql.err.IntegrityError)
    ERRORES_BD = (sqlite3.Error, pymysql.MySQLError)
except ImportError:
    pymysql = None
    CLIENT = None
    ERRORES_INTEGRIDAD = (sqlite3.IntegrityError,)
    ERRORES_BD = (sqlite3.Error,)


class ConexionError(Exception):
    """Excepción controlada cuando ocurre un error de conexión a la base de datos."""
    pass


def obtener_motor() -> str:
    """
    Retorna el motor de base de datos configurado en DB_ENGINE ('sqlite' o 'mysql').
    Por defecto retorna 'sqlite'.
    """
    return os.getenv("DB_ENGINE", "sqlite").strip().lower()


def marcador_sql() -> str:
    """
    Retorna el marcador de parámetros de consulta SQL según el conector:
    - '?' para SQLite
    - '%s' para PyMySQL
    Esto previene SQL Injection en cualquier motor.
    """
    return "?" if obtener_motor() == "sqlite" else "%s"


def _ruta_sqlite() -> str:
    """
    Calcula y retorna la ruta absoluta del archivo SQLite asegurando
    que se ubique dentro de la raíz del proyecto.
    """
    nombre_bd = os.getenv("DB_NAME", "viajes_aventura.db")
    ruta = Path(nombre_bd)
    if not ruta.is_absolute():
        ruta = RAIZ_PROYECTO / ruta
    return str(ruta)


def abrir_conexion() -> Any:
    """
    Abre y retorna una nueva conexión a la base de datos según el motor configurado en .env.
    Lanza ConexionError si la conexión no puede establecerse.
    """
    motor = obtener_motor()

    if motor == "sqlite":
        try:
            ruta = _ruta_sqlite()
            conn = sqlite3.connect(ruta)
            # Habilitar claves foráneas en SQLite
            conn.execute("PRAGMA foreign_keys = ON;")
            # Devolver filas como diccionarios o tuplas accesibles por nombre
            conn.row_factory = sqlite3.Row
            return conn
        except sqlite3.Error as e:
            raise ConexionError(f"No se pudo conectar a la base de datos SQLite: {e}")

    elif motor == "mysql":
        if pymysql is None:
            raise ConexionError(
                "El paquete 'pymysql' no está instalado en el entorno. "
                "Ejecute 'pip install PyMySQL' o use DB_ENGINE=sqlite."
            )
        try:
            host = os.getenv("DB_HOST", "localhost")
            port = int(os.getenv("DB_PORT", "3306"))
            user = os.getenv("DB_USER", "root")
            password = os.getenv("DB_PASSWORD", "")
            db_name = os.getenv("DB_NAME", "viajes_aventura")

            conn = pymysql.connect(
                host=host,
                port=port,
                user=user,
                password=password,
                database=db_name,
                cursorclass=pymysql.cursors.DictCursor,
                autocommit=False,
                client_flag=CLIENT.MULTI_STATEMENTS if CLIENT else 0,
            )
            return conn
        except pymysql.MySQLError as e:
            raise ConexionError(f"No se pudo conectar a MySQL ({host}:{port}): {e}")

    else:
        raise ConexionError(f"Motor de base de datos no reconocido: '{motor}'. Use 'sqlite' o 'mysql'.")


def cerrar_conexion(conn: Any) -> None:
    """Cierra la conexión de manera segura."""
    if conn:
        try:
            conn.close()
        except Exception:
            pass

