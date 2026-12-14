"""
User Data Access Object (UserDAO).
Persistence Layer.
"""
from datetime import datetime
from typing import Any, Dict, List, Optional
from ..connection import (
    DATABASE_ERRORS,
    INTEGRITY_ERRORS,
    close_connection,
    open_connection,
    sql_placeholder,
)


class UserDAO:
    """Parameterized database access for the 'users' table."""

    @staticmethod
    def find_by_email(email: str) -> Optional[Dict[str, Any]]:
        ph = sql_placeholder()
        sql = f"SELECT * FROM users WHERE LOWER(email) = LOWER({ph}) LIMIT 1"
        conn = open_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (email.strip(),))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            cursor.close()
            close_connection(conn)

    @staticmethod
    def find_by_id(user_id: int) -> Optional[Dict[str, Any]]:
        ph = sql_placeholder()
        sql = f"SELECT * FROM users WHERE id = {ph} LIMIT 1"
        conn = open_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (int(user_id),))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            cursor.close()
            close_connection(conn)

    @staticmethod
    def create(full_name: str, email: str, password_hash: str, role: str = "client") -> int:
        ph = sql_placeholder()
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        sql = f"""
            INSERT INTO users (full_name, email, password_hash, role, created_at)
            VALUES ({ph}, {ph}, {ph}, {ph}, {ph})
        """
        conn = open_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                sql,
                (full_name.strip(), email.strip().lower(), password_hash, role.strip().lower(), now_str),
            )
            conn.commit()
            return int(cursor.lastrowid)
        except INTEGRITY_ERRORS:
            conn.rollback()
            raise ValueError(f"Ya existe un usuario registrado con el correo: {email}")
        except DATABASE_ERRORS as exc:
            conn.rollback()
            raise RuntimeError(f"Error de base de datos al registrar usuario: {exc}")
        finally:
            cursor.close()
            close_connection(conn)

    @staticmethod
    def list_all() -> List[Dict[str, Any]]:
        sql = "SELECT id, full_name, email, password_hash, role, created_at FROM users ORDER BY id ASC"
        conn = open_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(sql)
            return [dict(row) for row in cursor.fetchall()]
        finally:
            cursor.close()
            close_connection(conn)
