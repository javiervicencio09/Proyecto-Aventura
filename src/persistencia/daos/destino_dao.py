"""
DAO de Destinos Turísticos.
Capa de Persistencia.
Encapsula el acceso a la tabla 'destinations'.
"""
from typing import Optional, Dict, Any, List
from ..conexion import abrir_conexion, cerrar_conexion, marcador_sql, ERRORES_BD


class DestinoDAO:
    """Acceso a datos para destinos turísticos."""

    @staticmethod
    def crear(name: str, base_cost: float, is_active: int = 1) -> int:
        """Crea un nuevo destino y retorna su identificador único."""
        m = marcador_sql()
        sql = f"INSERT INTO destinations (name, base_cost, is_active) VALUES ({m}, {m}, {m})"
        conn = abrir_conexion()
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (name.strip(), float(base_cost), int(is_active)))
            conn.commit()
            return cursor.lastrowid
        except ERRORES_BD as e:
            conn.rollback()
            raise RuntimeError(f"Error al registrar destino: {e}")
        finally:
            cursor.close()
            cerrar_conexion(conn)

    @staticmethod
    def buscar_por_id(destino_id: int) -> Optional[Dict[str, Any]]:
        """Retorna un destino por su ID."""
        m = marcador_sql()
        sql = f"SELECT * FROM destinations WHERE id = {m} LIMIT 1"
        conn = abrir_conexion()
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (destino_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            cursor.close()
            cerrar_conexion(conn)

    @staticmethod
    def listar_activos() -> List[Dict[str, Any]]:
        """Retorna la lista de destinos activos para comercialización."""
        sql = "SELECT * FROM destinations WHERE is_active = 1 ORDER BY name ASC"
        conn = abrir_conexion()
        cursor = conn.cursor()
        try:
            cursor.execute(sql)
            return [dict(r) for r in cursor.fetchall()]
        finally:
            cursor.close()
            cerrar_conexion(conn)

    @staticmethod
    def listar_todos() -> List[Dict[str, Any]]:
        """Retorna todos los destinos, activos e inactivos."""
        sql = "SELECT * FROM destinations ORDER BY id ASC"
        conn = abrir_conexion()
        cursor = conn.cursor()
        try:
            cursor.execute(sql)
            return [dict(r) for r in cursor.fetchall()]
        finally:
            cursor.close()
            cerrar_conexion(conn)

    @staticmethod
    def actualizar(destino_id: int, name: str, base_cost: float, is_active: int) -> bool:
        """Actualiza la información de un destino existente."""
        m = marcador_sql()
        sql = f"UPDATE destinations SET name = {m}, base_cost = {m}, is_active = {m} WHERE id = {m}"
        conn = abrir_conexion()
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (name.strip(), float(base_cost), int(is_active), destino_id))
            conn.commit()
            return cursor.rowcount > 0
        except ERRORES_BD as e:
            conn.rollback()
            raise RuntimeError(f"Error al actualizar destino: {e}")
        finally:
            cursor.close()
            cerrar_conexion(conn)

    @staticmethod
    def eliminar_logico(destino_id: int) -> bool:
        """Desactiva un destino sin borrar el registro histórico (soft-delete)."""
        m = marcador_sql()
        sql = f"UPDATE destinations SET is_active = 0 WHERE id = {m}"
        conn = abrir_conexion()
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (destino_id,))
            conn.commit()
            return cursor.rowcount > 0
        except ERRORES_BD as e:
            conn.rollback()
            raise RuntimeError(f"Error al desactivar destino: {e}")
        finally:
            cursor.close()
            cerrar_conexion(conn)

