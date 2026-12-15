"""
Reservation Data Access Object (ReservationDAO - Milestone 3).
Persistence Layer.
Handles atomic multi-passenger reservation creation, slot deduction, and cancellation.
"""
from datetime import datetime
from typing import Any, Dict, List, Optional
from ..connection import (
    DATABASE_ERRORS,
    close_connection,
    open_connection,
    sql_placeholder,
)


class ReservationDAO:
    """Transactional database operations for 'reservations' and 'reservation_passengers'."""

    @staticmethod
    def create_atomic_reservation(
        user_id: int,
        departure_id: int,
        passengers: List[Dict[str, str]],
        responsible_user_id: Optional[int] = None,
    ) -> int:
        """
        Atomically executes within ONE database transaction:
        1. Validates open departure and deducts N available slots (closing departure if 0 remain).
        2. Captures immutable unit_price_snapshot and itinerary_snapshot.
        3. Inserts reservation header in 'reservations'.
        4. Inserts all N passengers in 'reservation_passengers'.
        5. Initializes stage-by-stage rows in 'trip_progress' for every passenger and itinerary stop.
        """
        ph = sql_placeholder()
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        pax_count = len(passengers)
        if pax_count < 1:
            raise ValueError("La reserva debe incluir al menos 1 pasajero.")

        conn = open_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                f"""
                SELECT dep.*, p.name AS package_name, p.is_active AS package_is_active
                FROM package_departures dep
                INNER JOIN packages p ON dep.package_id = p.id
                WHERE dep.id = {ph}
                LIMIT 1
                """,
                (int(departure_id),),
            )
            dep_row = cursor.fetchone()
            if not dep_row:
                raise ValueError(f"No existe una salida programada con ID {departure_id}.")
            dep = dict(dep_row)

            if not int(dep["package_is_active"]):
                raise ValueError("El paquete turístico asociado a esta salida no se encuentra activo.")
            if dep["status"] != "open":
                raise ValueError(
                    f"La salida #{departure_id} no está abierta para reservas (estado actual: {dep['status']})."
                )
            if int(dep["available_slots"]) < pax_count:
                raise ValueError(
                    f"Cupos insuficientes en la salida seleccionada: solicitó {pax_count} cupo(s) "
                    f"y solo quedan {dep['available_slots']} disponible(s)."
                )

            # 1. Atomic slot deduction (status evaluated before mutating available_slots for MySQL compatibility)
            sql_deduct = f"""
                UPDATE package_departures
                SET status = CASE
                        WHEN available_slots = {ph} THEN 'closed'
                        ELSE 'open'
                    END,
                    available_slots = available_slots - {ph}
                WHERE id = {ph}
                  AND status = 'open'
                  AND available_slots >= {ph}
            """
            cursor.execute(sql_deduct, (pax_count, pax_count, int(departure_id), pax_count))
            if cursor.rowcount == 0:
                conn.rollback()
                raise ValueError("No fue posible confirmar los cupos; la disponibilidad cambió recientemente.")

            # 2. Fetch ordered stops for snapshot and initial trip_progress rows
            cursor.execute(
                f"""
                SELECT pd.id, pd.visit_order, d.name, d.country
                FROM package_destinations pd
                INNER JOIN destinations d ON pd.destination_id = d.id
                WHERE pd.package_id = {ph}
                ORDER BY pd.visit_order ASC
                """,
                (int(dep["package_id"]),),
            )
            stops = [dict(r) for r in cursor.fetchall()]
            if not stops:
                conn.rollback()
                raise ValueError("El paquete seleccionado no posee etapas de itinerario configuradas.")

            itinerary_snapshot = " -> ".join(
                f"{s['visit_order']}. {s['name']} ({s['country']})" for s in stops
            )
            unit_price = float(dep["price"])
            total_paid = unit_price * pax_count

            # 3. Insert reservation header
            sql_res = f"""
                INSERT INTO reservations (
                    user_id, departure_id, responsible_user_id, reservation_date,
                    passenger_count, unit_price_snapshot, total_paid, itinerary_snapshot, status
                )
                VALUES ({ph}, {ph}, {ph}, {ph}, {ph}, {ph}, {ph}, {ph}, 'confirmed')
            """
            cursor.execute(
                sql_res,
                (
                    int(user_id),
                    int(departure_id),
                    responsible_user_id,
                    now_str,
                    pax_count,
                    unit_price,
                    total_paid,
                    itinerary_snapshot,
                ),
            )
            reservation_id = int(cursor.lastrowid)

            # 4. Insert passengers and 5. Initialize trip_progress stages
            initial_author_id = int(responsible_user_id) if responsible_user_id else int(user_id)
            sql_pax = f"""
                INSERT INTO reservation_passengers (reservation_id, full_name, document_id, travel_status)
                VALUES ({ph}, {ph}, {ph}, 'pending')
            """
            sql_prog = f"""
                INSERT INTO trip_progress (
                    reservation_id, passenger_id, package_destination_id,
                    stage_status, updated_at, updated_by_user_id, notes
                )
                VALUES ({ph}, {ph}, {ph}, 'pending', {ph}, {ph}, '')
            """
            for pax in passengers:
                cursor.execute(
                    sql_pax,
                    (reservation_id, pax["full_name"].strip(), pax["document_id"].strip()),
                )
                passenger_id = int(cursor.lastrowid)
                for stop in stops:
                    cursor.execute(
                        sql_prog,
                        (reservation_id, passenger_id, int(stop["id"]), now_str, initial_author_id),
                    )

            conn.commit()
            return reservation_id
        except DATABASE_ERRORS as exc:
            conn.rollback()
            raise RuntimeError(f"Error de base de datos al confirmar la reserva: {exc}")
        finally:
            cursor.close()
            close_connection(conn)

    @staticmethod
    def find_by_id(reservation_id: int) -> Optional[Dict[str, Any]]:
        ph = sql_placeholder()
        sql = f"""
            SELECT r.*,
                   dep.package_id,
                   dep.start_date,
                   dep.end_date,
                   u.full_name AS user_name,
                   u.email AS user_email,
                   resp.full_name AS responsible_name,
                   p.name AS package_name
            FROM reservations r
            INNER JOIN users u ON r.user_id = u.id
            INNER JOIN package_departures dep ON r.departure_id = dep.id
            INNER JOIN packages p ON dep.package_id = p.id
            LEFT JOIN users resp ON r.responsible_user_id = resp.id
            WHERE r.id = {ph}
            LIMIT 1
        """
        conn = open_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (int(reservation_id),))
            row = cursor.fetchone()
            if not row:
                return None
            res = dict(row)
            cursor.execute(
                f"SELECT * FROM reservation_passengers WHERE reservation_id = {ph} ORDER BY id ASC",
                (int(reservation_id),),
            )
            res["passengers"] = [dict(px) for px in cursor.fetchall()]
            return res
        finally:
            cursor.close()
            close_connection(conn)

    @staticmethod
    def list_by_user(user_id: int) -> List[Dict[str, Any]]:
        ph = sql_placeholder()
        sql = f"""
            SELECT r.*,
                   dep.package_id,
                   dep.start_date,
                   dep.end_date,
                   u.full_name AS user_name,
                   u.email AS user_email,
                   resp.full_name AS responsible_name,
                   p.name AS package_name
            FROM reservations r
            INNER JOIN users u ON r.user_id = u.id
            INNER JOIN package_departures dep ON r.departure_id = dep.id
            INNER JOIN packages p ON dep.package_id = p.id
            LEFT JOIN users resp ON r.responsible_user_id = resp.id
            WHERE r.user_id = {ph}
            ORDER BY r.id DESC
        """
        conn = open_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (int(user_id),))
            reservations = [dict(r) for r in cursor.fetchall()]
            for res in reservations:
                cursor.execute(
                    f"SELECT * FROM reservation_passengers WHERE reservation_id = {ph} ORDER BY id ASC",
                    (int(res["id"]),),
                )
                res["passengers"] = [dict(px) for px in cursor.fetchall()]
            return reservations
        finally:
            cursor.close()
            close_connection(conn)

    @staticmethod
    def list_all() -> List[Dict[str, Any]]:
        ph = sql_placeholder()
        sql = """
            SELECT r.*,
                   dep.package_id,
                   dep.start_date,
                   dep.end_date,
                   u.full_name AS user_name,
                   u.email AS user_email,
                   resp.full_name AS responsible_name,
                   p.name AS package_name
            FROM reservations r
            INNER JOIN users u ON r.user_id = u.id
            INNER JOIN package_departures dep ON r.departure_id = dep.id
            INNER JOIN packages p ON dep.package_id = p.id
            LEFT JOIN users resp ON r.responsible_user_id = resp.id
            ORDER BY r.id DESC
        """
        conn = open_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(sql)
            reservations = [dict(r) for r in cursor.fetchall()]
            for res in reservations:
                cursor.execute(
                    f"SELECT * FROM reservation_passengers WHERE reservation_id = {ph} ORDER BY id ASC",
                    (int(res["id"]),),
                )
                res["passengers"] = [dict(px) for px in cursor.fetchall()]
            return reservations
        finally:
            cursor.close()
            close_connection(conn)

    @staticmethod
    def cancel_atomic_reservation(reservation_id: int) -> bool:
        """
        Atomically cancels an active reservation, marks all its passengers as 'cancelled',
        and restores passenger_count slots back to its scheduled departure.
        """
        ph = sql_placeholder()
        conn = open_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                f"SELECT id, departure_id, passenger_count, status FROM reservations WHERE id = {ph} LIMIT 1",
                (int(reservation_id),),
            )
            row = cursor.fetchone()
            if not row:
                raise ValueError(f"No existe una reserva con ID {reservation_id}.")
            res = dict(row)

            if res["status"] == "cancelled":
                raise ValueError("La reserva ya se encuentra cancelada.")
            if res["status"] == "completed":
                raise ValueError("No se puede cancelar una reserva cuyo viaje ya finalizó.")

            slots_to_restore = int(res["passenger_count"])
            departure_id = int(res["departure_id"])

            cursor.execute(
                f"UPDATE reservations SET status = 'cancelled' WHERE id = {ph}",
                (int(reservation_id),),
            )
            cursor.execute(
                f"UPDATE reservation_passengers SET travel_status = 'cancelled' WHERE reservation_id = {ph}",
                (int(reservation_id),),
            )
            cursor.execute(
                f"""
                UPDATE package_departures
                SET available_slots = CASE
                        WHEN (available_slots + {ph}) > total_slots THEN total_slots
                        ELSE (available_slots + {ph})
                    END,
                    status = CASE
                        WHEN status = 'cancelled' THEN 'cancelled'
                        ELSE 'open'
                    END
                WHERE id = {ph}
                """,
                (slots_to_restore, slots_to_restore, departure_id),
            )
            conn.commit()
            return True
        except DATABASE_ERRORS as exc:
            conn.rollback()
            raise RuntimeError(f"Error de base de datos al cancelar la reserva: {exc}")
        finally:
            cursor.close()
            close_connection(conn)
