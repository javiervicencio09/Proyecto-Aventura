"""
DAO de Paquetes Turísticos.
Capa de Persistencia.
Encapsula el acceso a las tablas 'packages' y 'package_destinations'.
"""
from typing import Optional, Dict, Any, List
from ..conexion import abrir_conexion, cerrar_conexion, marcador_sql, ERRORES_BD


class PaqueteDAO:
    """Acceso a datos para paquetes turísticos y su asociación con destinos."""

    @staticmethod
    def crear(name: str, start_date: str, end_date: str, total_cost: float, available_slots: int, destination_ids: List[int]) -> int:
        """
        Crea un paquete turístico y asocia sus destinos correspondientes en una sola transacción.
        """
        m = marcador_sql()
        sql_paquete = f"""
            INSERT INTO packages (name, start_date, end_date, total_cost, available_slots)
            VALUES ({m}, {m}, {m}, {m}, {m})
        """
        conn = abrir_conexion()
        cursor = conn.cursor()
        try:
            cursor.execute(sql_paquete, (name.strip(), start_date, end_date, float(total_cost), int(available_slots)))
            paquete_id = cursor.lastrowid

            if destination_ids:
                sql_pd = f"INSERT INTO package_destinations (package_id, destination_id) VALUES ({m}, {m})"
                for d_id in destination_ids:
                    cursor.execute(sql_pd, (paquete_id, int(d_id)))

            conn.commit()
            return paquete_id
        except ERRORES_BD as e:
            conn.rollback()
            raise RuntimeError(f"Error al registrar paquete turístico: {e}")
        finally:
            cursor.close()
            cerrar_conexion(conn)

    @staticmethod
    def buscar_por_id(paquete_id: int) -> Optional[Dict[str, Any]]:
        """Retorna la información completa de un paquete, incluyendo los destinos incluidos."""
        m = marcador_sql()
        conn = abrir_conexion()
        cursor = conn.cursor()
        try:
            sql_p = f"SELECT * FROM packages WHERE id = {m} LIMIT 1"
            cursor.execute(sql_p, (paquete_id,))
            row = cursor.fetchone()
            if not row:
                return None
            paquete = dict(row)

            # Obtener destinos asociados
            sql_d = f"""
                SELECT d.id, d.name, d.base_cost
                FROM destinations d
                INNER JOIN package_destinations pd ON d.id = pd.destination_id
                WHERE pd.package_id = {m}
            """
            cursor.execute(sql_d, (paquete_id,))
            paquete["destinos"] = [dict(d) for d in cursor.fetchall()]
            return paquete
        finally:
            cursor.close()
            cerrar_conexion(conn)

    @staticmethod
    def listar_todos() -> List[Dict[str, Any]]:
        """Retorna la lista de todos los paquetes turísticos registrados."""
        sql = "SELECT * FROM packages ORDER BY id DESC"
        conn = abrir_conexion()
        cursor = conn.cursor()
        try:
            cursor.execute(sql)
            paquetes = [dict(p) for p in cursor.fetchall()]
            return paquetes
        finally:
            cursor.close()
            cerrar_conexion(conn)

    @staticmethod
    def listar_con_cupos() -> List[Dict[str, Any]]:
        """Retorna paquetes turísticos con cupos disponibles (available_slots > 0)."""
        sql = "SELECT * FROM packages WHERE available_slots > 0 ORDER BY start_date ASC"
        conn = abrir_conexion()
        cursor = conn.cursor()
        try:
            cursor.execute(sql)
            return [dict(p) for p in cursor.fetchall()]
        finally:
            cursor.close()
            cerrar_conexion(conn)

    @staticmethod
    def actualizar_cupos(paquete_id: int, delta: int) -> bool:
        """
        Modifica los cupos disponibles sumando o restando 'delta' de forma atómica.
        delta = -1 al realizar reserva, delta = +1 al cancelar.
        Retorna True si la actualización fue exitosa y no dejó cupos negativos.
        """
        m = marcador_sql()
        sql = f"""
            UPDATE packages
            SET available_slots = available_slots + {m}
            WHERE id = {m} AND (available_slots + {m}) >= 0
        """
        conn = abrir_conexion()
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (delta, paquete_id, delta))
            conn.commit()
            return cursor.rowcount > 0
        except ERRORES_BD as e:
            conn.rollback()
            raise RuntimeError(f"Error al actualizar cupos del paquete: {e}")
        finally:
            cursor.close()
            cerrar_conexion(conn)

