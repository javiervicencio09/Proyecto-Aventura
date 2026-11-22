"""
DAO de Reservas.
Capa de Persistencia.
Encapsula el acceso a la tabla 'reservations'.
"""
from datetime import datetime
from typing import Optional, Dict, Any, List
from ..conexion import abrir_conexion, cerrar_conexion, marcador_sql, ERRORES_BD


class ReservaDAO:
    """Acceso a datos para el registro y consulta de reservas de clientes."""

    @staticmethod
    def crear(user_id: int, package_id: int, total_paid: float, status: str = "confirmada") -> int:
        """Inserta una reserva en la base de datos y retorna su ID generado."""
        m = marcador_sql()
        ahora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        sql = f"""
            INSERT INTO reservations (user_id, package_id, reservation_date, status, total_paid)
            VALUES ({m}, {m}, {m}, {m}, {m})
        """
        conn = abrir_conexion()
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (user_id, package_id, ahora, status, float(total_paid)))
            conn.commit()
            return cursor.lastrowid
        except ERRORES_BD as e:
            conn.rollback()
            raise RuntimeError(f"Error al registrar reserva en base de datos: {e}")
        finally:
            cursor.close()
            cerrar_conexion(conn)

    @staticmethod
    def buscar_por_id(reserva_id: int) -> Optional[Dict[str, Any]]:
        """Busca una reserva por su ID con datos del usuario y paquete asociado."""
        m = marcador_sql()
        sql = f"""
            SELECT r.*, u.full_name AS usuario_nombre, u.email AS usuario_email, p.name AS paquete_nombre
            FROM reservations r
            INNER JOIN users u ON r.user_id = u.id
            INNER JOIN packages p ON r.package_id = p.id
            WHERE r.id = {m}
            LIMIT 1
        """
        conn = abrir_conexion()
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (reserva_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            cursor.close()
            cerrar_conexion(conn)

    @staticmethod
    def listar_por_usuario(user_id: int) -> List[Dict[str, Any]]:
        """Retorna el historial de reservas de un usuario específico."""
        m = marcador_sql()
        sql = f"""
            SELECT r.*, p.name AS paquete_nombre, p.start_date, p.end_date
            FROM reservations r
            INNER JOIN packages p ON r.package_id = p.id
            WHERE r.user_id = {m}
            ORDER BY r.id DESC
        """
        conn = abrir_conexion()
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (user_id,))
            return [dict(row) for row in cursor.fetchall()]
        finally:
            cursor.close()
            cerrar_conexion(conn)

    @staticmethod
    def listar_todas() -> List[Dict[str, Any]]:
        """Retorna todas las reservas del sistema con detalles para administración."""
        sql = """
            SELECT r.*, u.full_name AS usuario_nombre, u.email AS usuario_email, p.name AS paquete_nombre
            FROM reservations r
            INNER JOIN users u ON r.user_id = u.id
            INNER JOIN packages p ON r.package_id = p.id
            ORDER BY r.id DESC
        """
        conn = abrir_conexion()
        cursor = conn.cursor()
        try:
            cursor.execute(sql)
            return [dict(row) for row in cursor.fetchall()]
        finally:
            cursor.close()
            cerrar_conexion(conn)

    @staticmethod
    def actualizar_estado(reserva_id: int, nuevo_estado: str) -> bool:
        """Actualiza el estado de una reserva (ej: 'confirmada', 'cancelada')."""
        m = marcador_sql()
        sql = f"UPDATE reservations SET status = {m} WHERE id = {m}"
        conn = abrir_conexion()
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (nuevo_estado.strip().lower(), reserva_id))
            conn.commit()
            return cursor.rowcount > 0
        except ERRORES_BD as e:
            conn.rollback()
            raise RuntimeError(f"Error al cambiar estado de la reserva: {e}")
        finally:
            cursor.close()
            cerrar_conexion(conn)

