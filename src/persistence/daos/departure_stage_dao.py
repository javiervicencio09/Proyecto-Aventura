from datetime import datetime
from typing import Any, Dict, List
from ..connection import (
    DATABASE_ERRORS,
    close_connection,
    open_connection,
    sql_placeholder,
)


class DepartureStageDAO:
    """Parameterized transactional access for 'departure_stages' and 'departure_stage_logs'."""

    @staticmethod
    def _ensure_stages_in_tx(cursor: Any, departure_id: int) -> None:
        ph = sql_placeholder()
        cursor.execute(
            f"""
            SELECT dep.package_id, pd.id AS package_destination_id
            FROM package_departures dep
            INNER JOIN package_destinations pd ON dep.package_id = pd.package_id
            LEFT JOIN departure_stages ds
                ON ds.departure_id = dep.id AND ds.package_destination_id = pd.id
            WHERE dep.id = {ph} AND ds.id IS NULL
            ORDER BY pd.visit_order ASC
            """,
            (int(departure_id),),
        )
        missing = [dict(r) for r in cursor.fetchall()]
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        for row in missing:
            cursor.execute(
                f"""
                INSERT INTO departure_stages (departure_id, package_destination_id, stage_status, updated_at, notes)
                VALUES ({ph}, {ph}, 'pending', {ph}, '')
                """,
                (int(departure_id), int(row["package_destination_id"]), now_str),
            )

    @staticmethod
    def list_stages_by_departure(departure_id: int) -> List[Dict[str, Any]]:
        ph = sql_placeholder()
        conn = open_connection()
        cursor = conn.cursor()
        try:
            DepartureStageDAO._ensure_stages_in_tx(cursor, int(departure_id))
            conn.commit()
            cursor.execute(
                f"""
                SELECT ds.*,
                       pd.visit_order,
                       d.name AS destination_name,
                       d.country AS destination_country,
                       COALESCE(u.full_name, '') AS responsible_name
                FROM departure_stages ds
                INNER JOIN package_destinations pd ON ds.package_destination_id = pd.id
                INNER JOIN destinations d ON pd.destination_id = d.id
                LEFT JOIN users u ON ds.updated_by_user_id = u.id
                WHERE ds.departure_id = {ph}
                ORDER BY pd.visit_order ASC
                """,
                (int(departure_id),),
            )
            return [dict(row) for row in cursor.fetchall()]
        finally:
            cursor.close()
            close_connection(conn)

    @staticmethod
    def list_logs_by_departure(departure_id: int) -> List[Dict[str, Any]]:
        ph = sql_placeholder()
        conn = open_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                f"""
                SELECT dsl.*,
                       pd.visit_order,
                       COALESCE(d.name, 'CIERRE DEL VIAJE') AS destination_name,
                       u.full_name AS responsible_name
                FROM departure_stage_logs dsl
                LEFT JOIN package_destinations pd ON dsl.package_destination_id = pd.id
                LEFT JOIN destinations d ON pd.destination_id = d.id
                INNER JOIN users u ON dsl.updated_by_user_id = u.id
                WHERE dsl.departure_id = {ph}
                ORDER BY dsl.updated_at ASC, dsl.id ASC
                """,
                (int(departure_id),),
            )
            return [dict(row) for row in cursor.fetchall()]
        finally:
            cursor.close()
            close_connection(conn)

    @staticmethod
    def list_passengers_by_departure(departure_id: int) -> List[Dict[str, Any]]:
        ph = sql_placeholder()
        conn = open_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                f"""
                SELECT rp.id AS passenger_id,
                       rp.full_name AS passenger_name,
                       rp.document_id,
                       rp.travel_status,
                       r.id AS reservation_id,
                       r.status AS reservation_status,
                       u.full_name AS client_name,
                       u.email AS client_email,
                       COALESCE(ru.full_name, '') AS responsible_name
                FROM reservation_passengers rp
                INNER JOIN reservations r ON rp.reservation_id = r.id
                INNER JOIN users u ON r.user_id = u.id
                LEFT JOIN users ru ON r.responsible_user_id = ru.id
                WHERE r.departure_id = {ph}
                  AND r.status != 'cancelled'
                ORDER BY r.id ASC, rp.id ASC
                """,
                (int(departure_id),),
            )
            return [dict(row) for row in cursor.fetchall()]
        finally:
            cursor.close()
            close_connection(conn)

    @staticmethod
    def update_stage_sequentially(
        departure_id: int,
        visit_order: int,
        new_status: str,
        updated_by_user_id: int,
        notes: str = "",
    ) -> Dict[str, Any]:
        """
        Atomically validates and applies sequential destination status transitions:
        - Enforces itinerary order (destination k can start only if k-1 is completed).
        - Enforces at most ONE destination 'in_progress' simultaneously per departure.
        - Requires 'pending' -> 'in_progress' -> 'completed' progression.
        - Logs every transition in 'departure_stage_logs' and syncs passenger progress.
        """
        ph = sql_placeholder()
        target_status = (new_status or "").strip().lower()
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        clean_notes = (notes or "").strip()

        conn = open_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                f"SELECT id, status FROM package_departures WHERE id = {ph} LIMIT 1",
                (int(departure_id),),
            )
            dep_row = cursor.fetchone()
            if not dep_row:
                raise ValueError(f"No existe una salida programada con ID {departure_id}.")
            dep = dict(dep_row)
            if dep["status"] == "cancelled":
                raise ValueError("No se puede actualizar el avance de una salida cancelada.")
            if dep["status"] == "completed":
                raise ValueError("Esta salida ya se encuentra finalizada y no admite más cambios.")

            DepartureStageDAO._ensure_stages_in_tx(cursor, int(departure_id))

            cursor.execute(
                f"""
                SELECT ds.*, pd.visit_order, d.name AS destination_name, d.country AS destination_country
                FROM departure_stages ds
                INNER JOIN package_destinations pd ON ds.package_destination_id = pd.id
                INNER JOIN destinations d ON pd.destination_id = d.id
                WHERE ds.departure_id = {ph}
                ORDER BY pd.visit_order ASC
                """,
                (int(departure_id),),
            )
            stages = [dict(r) for r in cursor.fetchall()]
            if not stages:
                raise ValueError("La salida seleccionada no posee destinos en su itinerario.")

            target_stage = next((s for s in stages if int(s["visit_order"]) == int(visit_order)), None)
            if target_stage is None:
                raise ValueError(
                    f"No existe el destino #{visit_order} en el itinerario de la salida #{departure_id}."
                )

            current_status = target_stage["stage_status"]
            if current_status == target_status:
                raise ValueError(
                    f"El destino #{visit_order} ({target_stage['destination_name']}) ya se encuentra en ese estado."
                )
            if current_status == "completed":
                raise ValueError(
                    f"El destino #{visit_order} ({target_stage['destination_name']}) ya está Finalizado y no puede modificarse."
                )
            if target_status == "pending":
                raise ValueError(
                    "No se permite retroceder un destino a estado Pendiente."
                )

            if target_status == "in_progress":
                active_other = next(
                    (s for s in stages if s["stage_status"] == "in_progress" and int(s["visit_order"]) != int(visit_order)),
                    None,
                )
                if active_other is not None:
                    raise ValueError(
                        f"No puede haber más de un destino 'En curso' simultáneamente en la misma salida. "
                        f"Primero finalice el destino #{active_other['visit_order']} ({active_other['destination_name']})."
                    )

                for prev in stages:
                    if int(prev["visit_order"]) < int(visit_order) and prev["stage_status"] != "completed":
                        raise ValueError(
                            f"Debe respetar el orden del itinerario: el destino #{prev['visit_order']} "
                            f"({prev['destination_name']}) aún no está Finalizado."
                        )

            elif target_status == "completed":
                if current_status != "in_progress":
                    raise ValueError(
                        f"El destino #{visit_order} ({target_stage['destination_name']}) debe estar 'En curso' "
                        f"antes de marcarlo como 'Finalizado'."
                    )
            else:
                raise ValueError(f"Estado de destino inválido: '{new_status}'.")

            cursor.execute(
                f"""
                UPDATE departure_stages
                SET stage_status = {ph},
                    updated_at = {ph},
                    updated_by_user_id = {ph},
                    notes = {ph}
                WHERE id = {ph}
                """,
                (target_status, now_str, int(updated_by_user_id), clean_notes, int(target_stage["id"])),
            )

            cursor.execute(
                f"""
                INSERT INTO departure_stage_logs (
                    departure_id, package_destination_id, previous_status, new_status,
                    updated_at, updated_by_user_id, notes
                )
                VALUES ({ph}, {ph}, {ph}, {ph}, {ph}, {ph}, {ph})
                """,
                (
                    int(departure_id),
                    int(target_stage["package_destination_id"]),
                    current_status,
                    target_status,
                    now_str,
                    int(updated_by_user_id),
                    clean_notes,
                ),
            )

            cursor.execute(
                f"""
                SELECT id FROM reservations
                WHERE departure_id = {ph} AND status != 'cancelled'
                """,
                (int(departure_id),),
            )
            res_ids = [
                int(r["id"] if isinstance(r, dict) else r[0])
                for r in cursor.fetchall()
            ]
            for res_id in res_ids:
                cursor.execute(
                    f"""
                    UPDATE trip_progress
                    SET stage_status = {ph},
                        updated_at = {ph},
                        updated_by_user_id = {ph},
                        notes = {ph}
                    WHERE reservation_id = {ph}
                      AND package_destination_id = {ph}
                    """,
                    (
                        target_status,
                        now_str,
                        int(updated_by_user_id),
                        clean_notes,
                        res_id,
                        int(target_stage["package_destination_id"]),
                    ),
                )
                if target_status == "in_progress":
                    cursor.execute(
                        f"UPDATE reservations SET status = 'in_progress' WHERE id = {ph} AND status IN ('pending', 'confirmed')",
                        (res_id,),
                    )
                    cursor.execute(
                        f"UPDATE reservation_passengers SET travel_status = 'traveling' WHERE reservation_id = {ph} AND travel_status = 'pending'",
                        (res_id,),
                    )

            conn.commit()
        except DATABASE_ERRORS as exc:
            conn.rollback()
            raise RuntimeError(f"Error al actualizar el estado del destino: {exc}")
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            close_connection(conn)

        updated_list = DepartureStageDAO.list_stages_by_departure(int(departure_id))
        return next(s for s in updated_list if int(s["visit_order"]) == int(visit_order))

    @staticmethod
    def finalize_departure_trip(
        departure_id: int,
        updated_by_user_id: int,
        notes: str = "",
    ) -> Dict[str, Any]:
        """
        Finalizes a scheduled departure ONLY when ALL its destinations are 'completed'.
        Blocks finalization if any destination remains 'pending' or 'in_progress'.
        """
        ph = sql_placeholder()
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        clean_notes = (notes or "").strip() or "Viaje finalizado tras completar todos los destinos del itinerario."

        conn = open_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                f"""
                SELECT dep.*, p.name AS package_name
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
            if dep["status"] == "cancelled":
                raise ValueError("No se puede finalizar una salida que fue cancelada.")
            if dep["status"] == "completed":
                raise ValueError(f"La salida #{departure_id} ya fue finalizada anteriormente.")

            DepartureStageDAO._ensure_stages_in_tx(cursor, int(departure_id))

            cursor.execute(
                f"""
                SELECT ds.stage_status, pd.visit_order, d.name AS destination_name
                FROM departure_stages ds
                INNER JOIN package_destinations pd ON ds.package_destination_id = pd.id
                INNER JOIN destinations d ON pd.destination_id = d.id
                WHERE ds.departure_id = {ph}
                ORDER BY pd.visit_order ASC
                """,
                (int(departure_id),),
            )
            stages = [dict(r) for r in cursor.fetchall()]
            if not stages:
                raise ValueError("La salida no tiene destinos configurados para finalizar.")

            unfinished = [
                f"#{s['visit_order']} {s['destination_name']} ({s['stage_status']})"
                for s in stages
                if s["stage_status"] != "completed"
            ]
            if unfinished:
                raise ValueError(
                    "No se puede finalizar el viaje: todos los destinos deben estar Finalizados. "
                    f"Pendientes/En curso: {', '.join(unfinished)}."
                )

            prev_status = dep["status"]
            cursor.execute(
                f"UPDATE package_departures SET status = 'completed' WHERE id = {ph}",
                (int(departure_id),),
            )

            cursor.execute(
                f"""
                SELECT id FROM reservations
                WHERE departure_id = {ph} AND status != 'cancelled'
                """,
                (int(departure_id),),
            )
            res_ids = [
                int(r["id"] if isinstance(r, dict) else r[0])
                for r in cursor.fetchall()
            ]
            for res_id in res_ids:
                cursor.execute(
                    f"UPDATE reservations SET status = 'completed' WHERE id = {ph}",
                    (res_id,),
                )
                cursor.execute(
                    f"UPDATE reservation_passengers SET travel_status = 'completed' WHERE reservation_id = {ph} AND travel_status != 'cancelled'",
                    (res_id,),
                )

            cursor.execute(
                f"""
                INSERT INTO departure_stage_logs (
                    departure_id, package_destination_id, previous_status, new_status,
                    updated_at, updated_by_user_id, notes
                )
                VALUES ({ph}, NULL, {ph}, 'completed', {ph}, {ph}, {ph})
                """,
                (int(departure_id), prev_status, now_str, int(updated_by_user_id), clean_notes),
            )

            conn.commit()
            return {
                "departure_id": int(departure_id),
                "package_name": dep["package_name"],
                "previous_status": prev_status,
                "new_status": "completed",
                "finalized_reservations": len(res_ids),
                "finalized_at": now_str,
            }
        except DATABASE_ERRORS as exc:
            conn.rollback()
            raise RuntimeError(f"Error al finalizar el viaje: {exc}")
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            close_connection(conn)
