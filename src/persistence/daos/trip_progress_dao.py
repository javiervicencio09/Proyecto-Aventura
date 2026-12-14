"""
Trip Progress Data Access Object (TripProgressDAO - Milestone 3).
Persistence Layer.
Manages stage-by-stage trip progress updates, automatic status synchronization,
and passenger reports filtered by package, period, and travel status.
"""
from datetime import datetime
from typing import Any, Dict, List, Optional
from ..connection import (
    DATABASE_ERRORS,
    close_connection,
    open_connection,
    sql_placeholder,
)


class TripProgressDAO:
    """Parameterized access for 'trip_progress' and Milestone 3 tracking queries."""

    @staticmethod
    def find_by_id(progress_id: int) -> Optional[Dict[str, Any]]:
        ph = sql_placeholder()
        sql = f"""
            SELECT tp.*,
                   rp.full_name AS passenger_name,
                   pd.visit_order,
                   d.name AS stage_name,
                   d.country AS stage_country,
                   u.full_name AS responsible_name,
                   r.status AS reservation_status
            FROM trip_progress tp
            INNER JOIN reservations r ON tp.reservation_id = r.id
            INNER JOIN reservation_passengers rp ON tp.passenger_id = rp.id
            INNER JOIN package_destinations pd ON tp.package_destination_id = pd.id
            INNER JOIN destinations d ON pd.destination_id = d.id
            INNER JOIN users u ON tp.updated_by_user_id = u.id
            WHERE tp.id = {ph}
            LIMIT 1
        """
        conn = open_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (int(progress_id),))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            cursor.close()
            close_connection(conn)

    @staticmethod
    def list_by_reservation(reservation_id: int) -> List[Dict[str, Any]]:
        ph = sql_placeholder()
        sql = f"""
            SELECT tp.*,
                   rp.full_name AS passenger_name,
                   pd.visit_order,
                   d.name AS stage_name,
                   d.country AS stage_country,
                   u.full_name AS responsible_name
            FROM trip_progress tp
            INNER JOIN reservation_passengers rp ON tp.passenger_id = rp.id
            INNER JOIN package_destinations pd ON tp.package_destination_id = pd.id
            INNER JOIN destinations d ON pd.destination_id = d.id
            INNER JOIN users u ON tp.updated_by_user_id = u.id
            WHERE tp.reservation_id = {ph}
            ORDER BY rp.id ASC, pd.visit_order ASC
        """
        conn = open_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (int(reservation_id),))
            return [dict(row) for row in cursor.fetchall()]
        finally:
            cursor.close()
            close_connection(conn)

    @staticmethod
    def update_stage_and_sync(
        progress_id: int,
        stage_status: str,
        updated_by_user_id: int,
        notes: str = "",
    ) -> Dict[str, Any]:
        """
        Atomically updates a stage in 'trip_progress', records timestamp & responsible admin,
        and synchronizes both the passenger's 'travel_status' and the reservation's 'status'.
        """
        ph = sql_placeholder()
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        conn = open_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                f"""
                SELECT tp.id, tp.reservation_id, tp.passenger_id, r.status AS reservation_status
                FROM trip_progress tp
                INNER JOIN reservations r ON tp.reservation_id = r.id
                WHERE tp.id = {ph}
                LIMIT 1
                """,
                (int(progress_id),),
            )
            current = cursor.fetchone()
            if not current:
                raise ValueError(f"No existe un registro de etapa con ID {progress_id}.")
            curr_dict = dict(current)

            if curr_dict["reservation_status"] == "cancelled":
                raise ValueError("No se puede registrar avance en una reserva cancelada.")

            reservation_id = int(curr_dict["reservation_id"])
            passenger_id = int(curr_dict["passenger_id"])

            # 1. Update stage row
            cursor.execute(
                f"""
                UPDATE trip_progress
                SET stage_status = {ph},
                    updated_at = {ph},
                    updated_by_user_id = {ph},
                    notes = {ph}
                WHERE id = {ph}
                """,
                (
                    stage_status.strip().lower(),
                    now_str,
                    int(updated_by_user_id),
                    (notes or "").strip(),
                    int(progress_id),
                ),
            )

            # 2. Compute and update passenger travel_status
            cursor.execute(
                f"SELECT stage_status FROM trip_progress WHERE passenger_id = {ph}",
                (passenger_id,),
            )
            pax_stages = [
                (r["stage_status"] if isinstance(r, dict) else r[0])
                for r in cursor.fetchall()
            ]
            if pax_stages and all(st == "completed" for st in pax_stages):
                new_pax_status = "completed"
            elif any(st in ("in_progress", "completed") for st in pax_stages):
                new_pax_status = "traveling"
            else:
                new_pax_status = "pending"

            cursor.execute(
                f"UPDATE reservation_passengers SET travel_status = {ph} WHERE id = {ph}",
                (new_pax_status, passenger_id),
            )

            # 3. Compute and update reservation status + responsible_user_id
            cursor.execute(
                f"SELECT travel_status FROM reservation_passengers WHERE reservation_id = {ph}",
                (reservation_id,),
            )
            all_pax_statuses = [
                (r["travel_status"] if isinstance(r, dict) else r[0])
                for r in cursor.fetchall()
            ]
            if all_pax_statuses and all(st == "completed" for st in all_pax_statuses):
                new_res_status = "completed"
            elif any(st in ("traveling", "completed") for st in all_pax_statuses):
                new_res_status = "in_progress"
            else:
                new_res_status = "confirmed"

            cursor.execute(
                f"""
                UPDATE reservations
                SET status = {ph},
                    responsible_user_id = {ph}
                WHERE id = {ph}
                """,
                (new_res_status, int(updated_by_user_id), reservation_id),
            )

            conn.commit()
        except DATABASE_ERRORS as exc:
            conn.rollback()
            raise RuntimeError(f"Error de base de datos al registrar avance de etapa: {exc}")
        finally:
            cursor.close()
            close_connection(conn)

        updated = TripProgressDAO.find_by_id(progress_id)
        assert updated is not None
        return updated

    @staticmethod
    def query_passengers_filtered(
        package_id: Optional[int] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        travel_status: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Queries passengers filtered by package, departure period, and travel status."""
        ph = sql_placeholder()
        conditions = []
        params: List[Any] = []

        if package_id is not None:
            conditions.append(f"p.id = {ph}")
            params.append(int(package_id))
        if date_from:
            conditions.append(f"dep.start_date >= {ph}")
            params.append(date_from.strip())
        if date_to:
            conditions.append(f"dep.start_date <= {ph}")
            params.append(date_to.strip())
        if travel_status:
            conditions.append(f"rp.travel_status = {ph}")
            params.append(travel_status.strip().lower())

        where_sql = ("WHERE " + " AND ".join(conditions)) if conditions else ""
        sql = f"""
            SELECT rp.id AS passenger_id,
                   rp.full_name AS passenger_name,
                   rp.document_id,
                   rp.travel_status,
                   r.id AS reservation_id,
                   r.status AS reservation_status,
                   u.full_name AS buyer_name,
                   p.id AS package_id,
                   p.name AS package_name,
                   dep.id AS departure_id,
                   dep.start_date,
                   dep.end_date
            FROM reservation_passengers rp
            INNER JOIN reservations r ON rp.reservation_id = r.id
            INNER JOIN users u ON r.user_id = u.id
            INNER JOIN package_departures dep ON r.departure_id = dep.id
            INNER JOIN packages p ON dep.package_id = p.id
            {where_sql}
            ORDER BY dep.start_date DESC, rp.id ASC
        """
        conn = open_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(sql, tuple(params))
            return [dict(row) for row in cursor.fetchall()]
        finally:
            cursor.close()
            close_connection(conn)
