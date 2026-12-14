"""
Persistence Layer Package.
Centralizes database connections, schema setup, and parameterized DAOs.
"""
from .connection import (
    DatabaseConnectionError,
    close_connection,
    get_engine,
    get_sqlite_path,
    open_connection,
    sql_placeholder,
)
from .database import initialize_database, seed_initial_data

__all__ = [
    "DatabaseConnectionError",
    "close_connection",
    "get_engine",
    "get_sqlite_path",
    "open_connection",
    "sql_placeholder",
    "initialize_database",
    "seed_initial_data",
]
