"""
Reservation Management Service (ReservationService - Milestone 3).
Service Layer.
"""
from typing import Any, Dict, List, Optional
from ..domain.passenger import Passenger
from ..domain.reservation import Reservation
from ..domain.trip_progress import TripProgress
from ..domain.user import User
from ..persistence.daos.package_dao import PackageDAO
from ..persistence.daos.reservation_dao import ReservationDAO
from ..persistence.daos.trip_progress_dao import TripProgressDAO
from ..persistence.daos.user_dao import UserDAO
from .authorization import require_admin, require_authenticated, require_owner_or_admin


class ReservationService:
    """
    Implements Milestone 3 reservation rules:
    - Multi-passenger reservations on specific scheduled departures
    - Atomic slot validation and deduction
    - Immutable historical snapshots (price and itinerary)
    - Strict permission filtering (clients only see and cancel their own reservations)
    """

    def __init__(
        self,
        reservation_dao: Optional[ReservationDAO] = None,
        package_dao: Optional[PackageDAO] = None,
        user_dao: Optional[UserDAO] = None,
        trip_progress_dao: Optional[TripProgressDAO] = None,
    ) -> None:
        self.reservation_dao = reservation_dao or ReservationDAO()
        self.package_dao = package_dao or PackageDAO()
        self.user_dao = user_dao or UserDAO()
        self.trip_progress_dao = trip_progress_dao or TripProgressDAO()

    @staticmethod
    def _map_passenger(row: Dict[str, Any]) -> Passenger:
        return Passenger(
            id=int(row["id"]),
            reservation_id=int(row["reservation_id"]),
            full_name=row["full_name"],
            document_id=row["document_id"],
            travel_status=row["travel_status"],
        )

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

    def _map_reservation(self, row: Dict[str, Any], include_progress: bool = False) -> Reservation:
        passengers = [self._map_passenger(p) for p in row.get("passengers", [])]
        progress_records: List[TripProgress] = []
        if include_progress:
            prog_rows = self.trip_progress_dao.list_by_reservation(int(row["id"]))
            progress_records = [self._map_progress(pr) for pr in prog_rows]

        return Reservation(
            id=int(row["id"]),
            user_id=int(row["user_id"]),
            departure_id=int(row["departure_id"]),
            responsible_user_id=int(row["responsible_user_id"]) if row.get("responsible_user_id") else None,
            reservation_date=str(row["reservation_date"]) if row.get("reservation_date") else None,
            passenger_count=int(row["passenger_count"]),
            unit_price_snapshot=float(row["unit_price_snapshot"]),
            total_paid=float(row["total_paid"]),
            itinerary_snapshot=row["itinerary_snapshot"],
            status=row["status"],
            package_id=int(row["package_id"]) if row.get("package_id") else None,
            package_name=row.get("package_name") or "",
            user_name=row.get("user_name") or "",
            user_email=row.get("user_email") or "",
            responsible_name=row.get("responsible_name") or "",
            start_date=str(row.get("start_date") or ""),
            end_date=str(row.get("end_date") or ""),
            passengers=passengers,
            progress_records=progress_records,
        )

    def create_reservation(
        self,
        actor: User,
        departure_id: int,
        passengers_data: List[Dict[str, str]],
    ) -> Reservation:
        """
        Validates passenger entities and departure capacity, then atomically creates
        the reservation, passenger rows, and stage tracking records.
        """
        user = require_authenticated(actor)

        if not passengers_data:
            raise ValueError("Debe ingresar al menos 1 pasajero para realizar la reserva.")

        validated_passengers: List[Passenger] = []
        seen_documents = set()
        for idx, pax_raw in enumerate(passengers_data, start=1):
            pax = Passenger(
                full_name=pax_raw.get("full_name", ""),
                document_id=pax_raw.get("document_id", ""),
            )
            doc_norm = pax.document_id.lower()
            if doc_norm in seen_documents:
                raise ValueError(
                    f"El documento '{pax.document_id}' (pasajero #{idx}) está duplicado dentro de la misma reserva."
                )
            seen_documents.add(doc_norm)
            validated_passengers.append(pax)

        reservation_id = self.reservation_dao.create_atomic_reservation(
            user_id=int(user.id),
            departure_id=int(departure_id),
            passengers=[
                {"full_name": p.full_name, "document_id": p.document_id}
                for p in validated_passengers
            ],
        )
        created = self.get_reservation_detail(user, reservation_id)
        return created

    def list_my_reservations(self, actor: User) -> List[Reservation]:
        """Returns reservations strictly filtered to the authenticated client."""
        user = require_authenticated(actor)
        rows = self.reservation_dao.list_by_user(int(user.id))
        return [self._map_reservation(row, include_progress=False) for row in rows]

    def list_all_reservations(self, actor: User) -> List[Reservation]:
        """Returns all reservations across the agency. Requires Administrator role."""
        require_admin(actor)
        rows = self.reservation_dao.list_all()
        return [self._map_reservation(row, include_progress=False) for row in rows]

    def get_reservation_detail(self, actor: User, reservation_id: int) -> Reservation:
        """
        Fetches a reservation including its passengers, historical price/itinerary snapshot,
        and stage-by-stage trip progress. Enforces owner-or-admin authorization.
        """
        require_authenticated(actor)
        row = self.reservation_dao.find_by_id(int(reservation_id))
        if not row:
            raise ValueError(f"No existe una reserva con ID {reservation_id}.")

        require_owner_or_admin(actor, int(row["user_id"]))
        return self._map_reservation(row, include_progress=True)

    def cancel_reservation(self, actor: User, reservation_id: int) -> bool:
        """
        Cancels an active reservation and restores its reserved slots to the scheduled departure.
        Enforces owner-or-admin authorization in the service layer.
        """
        require_authenticated(actor)
        row = self.reservation_dao.find_by_id(int(reservation_id))
        if not row:
            raise ValueError(f"No existe una reserva con ID {reservation_id}.")

        require_owner_or_admin(actor, int(row["user_id"]))
        # Validate cancellation state transitions via domain entity
        reservation = self._map_reservation(row, include_progress=False)
        reservation.cancel()

        return self.reservation_dao.cancel_atomic_reservation(int(reservation_id))
