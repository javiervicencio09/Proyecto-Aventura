"""
Trip Progress and Agency Reporting Service (TripProgressService - Milestone 3).
Service Layer.
"""
from datetime import datetime
from typing import Any, Dict, List, Optional
from ..domain.passenger import TRAVEL_STATUS_LABELS, VALID_TRAVEL_STATUSES
from ..domain.reservation import RESERVATION_STATUS_LABELS
from ..domain.trip_progress import TripProgress, VALID_STAGE_STATUSES
from ..domain.user import User
from ..persistence.daos.reservation_dao import ReservationDAO
from ..persistence.daos.trip_progress_dao import TripProgressDAO
from .authorization import require_admin, require_authenticated, require_owner_or_admin


class TripProgressService:
    """
    Implements Milestone 3 trip tracking and agency passenger queries:
    - Stage status updates ('pending', 'in_progress', 'completed') with timestamp & responsible admin
    - Automatic synchronization of passenger travel_status and reservation status
    - Agency report of passengers filtered by package, period, and status
    """

    def __init__(
        self,
        trip_progress_dao: Optional[TripProgressDAO] = None,
        reservation_dao: Optional[ReservationDAO] = None,
    ) -> None:
        self.trip_progress_dao = trip_progress_dao or TripProgressDAO()
        self.reservation_dao = reservation_dao or ReservationDAO()

    @staticmethod
    def _map_progress(row: Dict[str, Any]) -> TripProgress:
        return TripProgress(
            id=int(row["id"]),
            reservation_id=int(row["reservation_id"]),
            passenger_id=int(row["passenger_id"]),
            package_destination_id=int(row["package_destination_id"]),
            updated_by_user_id=int(row["updated_by_user_id"]),
            stage_status=row["stage_status"],
            updated_at=str(row["updated_at"]) if row.get("updated_at") else None,
            notes=row.get("notes") or "",
            visit_order=int(row["visit_order"]) if row.get("visit_order") is not None else None,
            stage_name=row.get("stage_name") or "",
            stage_country=row.get("stage_country") or "",
            passenger_name=row.get("passenger_name") or "",
            responsible_name=row.get("responsible_name") or "",
        )

    def get_reservation_progress(self, actor: User, reservation_id: int) -> List[TripProgress]:
        """Returns all stage progress records for a reservation (owner client or Admin)."""
        require_authenticated(actor)
        res_row = self.reservation_dao.find_by_id(int(reservation_id))
        if not res_row:
            raise ValueError(f"No existe una reserva con ID {reservation_id}.")
        require_owner_or_admin(actor, int(res_row["user_id"]))

        rows = self.trip_progress_dao.list_by_reservation(int(reservation_id))
        return [self._map_progress(row) for row in rows]

    def update_stage_progress(
        self,
        actor: User,
        progress_id: int,
        new_status: str,
        notes: str = "",
    ) -> TripProgress:
        """
        Records stage progress by an Administrator, conserving update timestamp,
        responsible admin user, notes, and synchronizing passenger/reservation status.
        """
        admin = require_admin(actor)
        cleaned_status = (new_status or "").strip().lower()
        if cleaned_status not in VALID_STAGE_STATUSES:
            raise ValueError(
                f"Estado de etapa inválido: '{new_status}'. Use uno de: {', '.join(VALID_STAGE_STATUSES)}."
            )

        current_row = self.trip_progress_dao.find_by_id(int(progress_id))
        if not current_row:
            raise ValueError(f"No existe un registro de avance con ID {progress_id}.")

        entity = self._map_progress(current_row)
        entity.record_progress(cleaned_status, int(admin.id), notes)

        updated_row = self.trip_progress_dao.update_stage_and_sync(
            progress_id=int(progress_id),
            stage_status=entity.stage_status,
            updated_by_user_id=int(admin.id),
            notes=entity.notes,
        )
        return self._map_progress(updated_row)

    def query_passengers_report(
        self,
        actor: User,
        package_id: Optional[int] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        travel_status: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Agency report: queries passengers filtered by package, departure date period,
        and passenger travel status. Requires Administrator role.
        """
        require_admin(actor)

        cleaned_from = (date_from or "").strip() or None
        cleaned_to = (date_to or "").strip() or None
        cleaned_status = (travel_status or "").strip().lower() or None

        if cleaned_from:
            try:
                dt_from = datetime.strptime(cleaned_from, "%Y-%m-%d")
            except ValueError:
                raise ValueError("La fecha 'desde' debe tener formato AAAA-MM-DD.")
        else:
            dt_from = None

        if cleaned_to:
            try:
                dt_to = datetime.strptime(cleaned_to, "%Y-%m-%d")
            except ValueError:
                raise ValueError("La fecha 'hasta' debe tener formato AAAA-MM-DD.")
        else:
            dt_to = None

        if dt_from and dt_to and dt_to < dt_from:
            raise ValueError("La fecha 'hasta' no puede ser anterior a la fecha 'desde'.")

        if cleaned_status and cleaned_status not in VALID_TRAVEL_STATUSES:
            raise ValueError(
                f"Estado de pasajero inválido: '{travel_status}'. Valores válidos: {', '.join(VALID_TRAVEL_STATUSES)}."
            )

        rows = self.trip_progress_dao.query_passengers_filtered(
            package_id=package_id,
            date_from=cleaned_from,
            date_to=cleaned_to,
            travel_status=cleaned_status,
        )
        for row in rows:
            row["travel_status_label"] = TRAVEL_STATUS_LABELS.get(
                row["travel_status"], row["travel_status"].upper()
            )
            row["reservation_status_label"] = RESERVATION_STATUS_LABELS.get(
                row["reservation_status"], row["reservation_status"].upper()
            )
        return rows
