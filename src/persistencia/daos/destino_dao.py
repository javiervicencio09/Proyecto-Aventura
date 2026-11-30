"""
DAO de Destinos Turísticos.
Capa de Persistencia.
Encapsula el acceso a la tabla 'destinations' usando consultas SQL parametrizadas.
"""
from typing import Optional, Dict, Any, List
from ..conexion import abrir_conexion, cerrar_conexion, marcador_sql, ERRORES_BD


class DestinoDAO:
    """Acceso a datos para destinos turísticos."""

    @staticmethod
    def crear(name: str, base_cost: float, is_active: int = 1, description: str = "") -> int:
        """Crea un nuevo destino y retorna su identificador único."""
        m = marcador_sql()
        sql = f"INSERT INTO destinations (name, description, base_cost, is_active) VALUES ({m}, {m}, {m}, {m})"
        conn = abrir_conexion()
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (name.strip(), (description or "").strip(), float(base_cost), int(is_active)))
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
    def buscar_por_nombre(name: str) -> Optional[Dict[str, Any]]:
        """Busca un destino por nombre exacto (sin distinguir mayúsculas/minúsculas)."""
        m = marcador_sql()
        sql = f"SELECT * FROM destinations WHERE LOWER(name) = LOWER({m}) LIMIT 1"
        conn = abrir_conexion()
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (name.strip(),))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            cursor.close()
            cerrar_conexion(conn)

    @staticmethod
    def buscar_por_termino(termino: str, solo_activos: bool = False) -> List[Dict[str, Any]]:
        """Busca destinos cuyo nombre o descripción coincidan parcialmente con el término."""
        m = marcador_sql()
        like_param = f"%{termino.strip().lower()}%"
        filtro_activo = "AND is_active = 1" if solo_activos else ""
        sql = f"""
            SELECT * FROM destinations
            WHERE (LOWER(name) LIKE {m} OR LOWER(COALESCE(description, '')) LIKE {m})
            {filtro_activo}
            ORDER BY id ASC
        """
        conn = abrir_conexion()
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (like_param, like_param))
            return [dict(r) for r in cursor.fetchall()]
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
    def actualizar(destino_id: int, name: str, base_cost: float, is_active: int, description: str = "") -> bool:
        """Actualiza la información de un destino existente."""
        m = marcador_sql()
        sql = f"""
            UPDATE destinations
            SET name = {m}, description = {m}, base_cost = {m}, is_active = {m}
            WHERE id = {m}
        """
        conn = abrir_conexion()
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (name.strip(), (description or "").strip(), float(base_cost), int(is_active), destino_id))
            conn.commit()
            return cursor.rowcount > 0
        except ERRORES_BD as e:
            conn.rollback()
            raise RuntimeError(f"Error al actualizar destino: {e}")
        finally:
            cursor.close()
            cerrar_conexion(conn)

    @staticmethod
    def contar_paquetes_asociados(destino_id: int) -> int:
        """Retorna la cantidad de paquetes que incluyen este destino."""
        m = marcador_sql()
        sql = f"SELECT COUNT(*) AS total FROM package_destinations WHERE destination_id = {m}"
        conn = abrir_conexion()
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (destino_id,))
            row = cursor.fetchone()
            return int(row["total"] if isinstance(row, dict) else row[0])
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

    @staticmethod
    def reactivar(destino_id: int) -> bool:
        """Reactiva un destino previamente retirado."""
        m = marcador_sql()
        sql = f"UPDATE destinations SET is_active = 1 WHERE id = {m}"
        conn = abrir_conexion()
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (destino_id,))
            conn.commit()
            return cursor.rowcount > 0
        except ERRORES_BD as e:
            conn.rollback()
            raise RuntimeError(f"Error al reactivar destino: {e}")
        finally:
            cursor.close()
            cerrar_conexion(conn)

    @staticmethod
    def eliminar_fisico(destino_id: int) -> bool:
        """Elimina físicamente un destino de la tabla (solo si no tiene dependencias)."""
        m = marcador_sql()
        sql = f"DELETE FROM destinations WHERE id = {m}"
        conn = abrir_conexion()
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (destino_id,))
            conn.commit()
            return cursor.rowcount > 0
        except ERRORES_BD as e:
            conn.rollback()
            raise RuntimeError(f"Error al eliminar destino: {e}")
        finally:
            cursor.close()
            cerrar_conexion(conn)
