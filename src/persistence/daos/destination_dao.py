"""
Destination Data Access Object (DestinationDAO - Milestone 1).
Persistence Layer.
"""
from typing import Any, Dict, List, Optional
from ..connection import (
    DATABASE_ERRORS,
    INTEGRITY_ERRORS,
    close_connection,
    open_connection,
    sql_placeholder,
)


class DestinationDAO:
    """Parameterized CRUD access for the 'destinations' master table."""

    @staticmethod
    def create(
        name: str,
        country: str,
        base_cost: float,
        is_active: bool = True,
        description: str = "",
    ) -> int:
        ph = sql_placeholder()
        sql = f"""
            INSERT INTO destinations (name, country, description, base_cost, is_active)
            VALUES ({ph}, {ph}, {ph}, {ph}, {ph})
        """
        conn = open_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                sql,
                (
                    name.strip(),
                    country.strip(),
                    (description or "").strip(),
                    float(base_cost),
                    1 if is_active else 0,
                ),
            )
            conn.commit()
            return int(cursor.lastrowid)
        except INTEGRITY_ERRORS:
            conn.rollback()
            raise ValueError(f"Ya existe un destino registrado con el nombre '{name}'.")
        except DATABASE_ERRORS as exc:
            conn.rollback()
            raise RuntimeError(f"Error de base de datos al registrar destino: {exc}")
        finally:
            cursor.close()
            close_connection(conn)

    @staticmethod
    def find_by_id(destination_id: int) -> Optional[Dict[str, Any]]:
        ph = sql_placeholder()
        sql = f"SELECT * FROM destinations WHERE id = {ph} LIMIT 1"
        conn = open_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (int(destination_id),))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            cursor.close()
            close_connection(conn)

    @staticmethod
    def find_by_name(name: str) -> Optional[Dict[str, Any]]:
        ph = sql_placeholder()
        sql = f"SELECT * FROM destinations WHERE LOWER(name) = LOWER({ph}) LIMIT 1"
        conn = open_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (name.strip(),))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            cursor.close()
            close_connection(conn)

    @staticmethod
    def search_by_term(term: str, only_active: bool = False) -> List[Dict[str, Any]]:
        ph = sql_placeholder()
        like_param = f"%{term.strip().lower()}%"
        active_filter = "AND is_active = 1" if only_active else ""
        sql = f"""
            SELECT * FROM destinations
            WHERE (
                LOWER(name) LIKE {ph}
                OR LOWER(country) LIKE {ph}
                OR LOWER(COALESCE(description, '')) LIKE {ph}
            )
            {active_filter}
            ORDER BY id ASC
        """
        conn = open_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (like_param, like_param, like_param))
            return [dict(row) for row in cursor.fetchall()]
        finally:
            cursor.close()
            close_connection(conn)

    @staticmethod
    def list_active() -> List[Dict[str, Any]]:
        sql = "SELECT * FROM destinations WHERE is_active = 1 ORDER BY id ASC"
        conn = open_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(sql)
            return [dict(row) for row in cursor.fetchall()]
        finally:
            cursor.close()
            close_connection(conn)

    @staticmethod
    def list_all() -> List[Dict[str, Any]]:
        sql = "SELECT * FROM destinations ORDER BY id ASC"
        conn = open_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(sql)
            return [dict(row) for row in cursor.fetchall()]
        finally:
            cursor.close()
            close_connection(conn)

    @staticmethod
    def update(
        destination_id: int,
        name: str,
        country: str,
        base_cost: float,
        is_active: bool,
        description: str = "",
    ) -> bool:
        ph = sql_placeholder()
        sql = f"""
            UPDATE destinations
            SET name = {ph}, country = {ph}, description = {ph}, base_cost = {ph}, is_active = {ph}
            WHERE id = {ph}
        """
        conn = open_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                sql,
                (
                    name.strip(),
                    country.strip(),
                    (description or "").strip(),
                    float(base_cost),
                    1 if is_active else 0,
                    int(destination_id),
                ),
            )
            conn.commit()
            return cursor.rowcount > 0
        except INTEGRITY_ERRORS:
            conn.rollback()
            raise ValueError(f"Ya existe otro destino registrado con el nombre '{name}'.")
        except DATABASE_ERRORS as exc:
            conn.rollback()
            raise RuntimeError(f"Error al actualizar destino: {exc}")
        finally:
            cursor.close()
            close_connection(conn)

    @staticmethod
    def count_associated_packages(destination_id: int) -> int:
        ph = sql_placeholder()
        sql = f"SELECT COUNT(*) AS total FROM package_destinations WHERE destination_id = {ph}"
        conn = open_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (int(destination_id),))
            row = cursor.fetchone()
            return int(row["total"] if isinstance(row, dict) else row[0])
        finally:
            cursor.close()
            close_connection(conn)

    @staticmethod
    def set_active_state(destination_id: int, is_active: bool) -> bool:
        ph = sql_placeholder()
        sql = f"UPDATE destinations SET is_active = {ph} WHERE id = {ph}"
        conn = open_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (1 if is_active else 0, int(destination_id)))
            conn.commit()
            return cursor.rowcount > 0
        except DATABASE_ERRORS as exc:
            conn.rollback()
            raise RuntimeError(f"Error al cambiar estado del destino: {exc}")
        finally:
            cursor.close()
            close_connection(conn)

    @staticmethod
    def delete_physical(destination_id: int) -> bool:
        ph = sql_placeholder()
        sql = f"DELETE FROM destinations WHERE id = {ph}"
        conn = open_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (int(destination_id),))
            conn.commit()
            return cursor.rowcount > 0
        except INTEGRITY_ERRORS:
            conn.rollback()
            raise ValueError(
                "No se puede eliminar físicamente este destino porque está asociado a paquetes registrados."
            )
        except DATABASE_ERRORS as exc:
            conn.rollback()
            raise RuntimeError(f"Error al eliminar destino: {exc}")
        finally:
            cursor.close()
            close_connection(conn)
