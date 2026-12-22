from typing import Any, Dict, List, Optional
from ..domain.passenger import Passenger
from ..domain.reservation import Reservation
from ..domain.security import hash_password, validate_password_strength
from ..domain.trip_progress import TripProgress
from ..domain.user import User
from ..persistence.daos.package_dao import PackageDAO
from ..persistence.daos.reservation_dao import ReservationDAO
from ..persistence.daos.trip_progress_dao import TripProgressDAO
from ..persistence.daos.user_dao import UserDAO
from .authorization import (
    require_admin,
    require_assistant_or_admin,
    require_authenticated,
    require_owner_or_admin,
)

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

    @staticmethod
    def _validate_passengers_list(passengers_data: List[Dict[str, str]]) -> List[Passenger]:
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
        return validated_passengers

    def _verify_departure_slots(self, departure_id: int, requested_slots: int) -> Dict[str, Any]:
        dep = self.package_dao.find_departure_by_id(int(departure_id))
        if not dep:
            raise ValueError(f"No existe una salida programada con ID {departure_id}.")
        if not int(dep["package_is_active"]):
            raise ValueError("El paquete turístico asociado a esta salida no se encuentra activo.")
        if dep["status"] != "open":
            raise ValueError(
                f"La salida #{departure_id} no está abierta para nuevos registros (estado actual: {dep['status']})."
            )
        if int(dep["available_slots"]) < int(requested_slots):
            raise ValueError(
                f"Registro rechazado: sin cupos suficientes en la salida #{departure_id}. "
                f"Solicitó {requested_slots} cupo(s) y quedan {dep['available_slots']} disponible(s)."
            )
        return dep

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
        validated_passengers = self._validate_passengers_list(passengers_data)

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

    def register_client_and_assign_to_departure(
        self,
        actor: User,
        departure_id: int,
        client_full_name: str,
        client_email: str,
        client_password: str,
        passengers_data: List[Dict[str, str]],
    ) -> Reservation:
        """
        Travel Assistant / Admin operation (RF-17):
        Strictly verifies permissions and departure slot availability BEFORE creating
        the new client account, then atomically creates the reservation with the
        assistant recorded as responsible_user_id.
        """
        staff = require_assistant_or_admin(actor)
        validated_passengers = self._validate_passengers_list(passengers_data)
        self._verify_departure_slots(int(departure_id), len(validated_passengers))

        validate_password_strength(client_password)
        pw_hash = hash_password(client_password)
        new_client = User(
            full_name=client_full_name,
            email=client_email,
            password_hash=pw_hash,
            role="client",
        )
        if self.user_dao.find_by_email(new_client.email):
            raise ValueError(f"Ya existe una cuenta registrada con el correo '{new_client.email}'.")

        client_id = self.user_dao.create(
            full_name=new_client.full_name,
            email=new_client.email,
            password_hash=new_client.password_hash,
            role="client",
        )
        reservation_id = self.reservation_dao.create_atomic_reservation(
            user_id=client_id,
            departure_id=int(departure_id),
            passengers=[
                {"full_name": p.full_name, "document_id": p.document_id}
                for p in validated_passengers
            ],
            responsible_user_id=int(staff.id),
        )
        return self.get_reservation_detail(staff, reservation_id)

    def assign_existing_client_to_departure(
        self,
        actor: User,
        departure_id: int,
        client_email: str,
        passengers_data: List[Dict[str, str]],
    ) -> Reservation:
        """
        Travel Assistant / Admin operation (RF-17):
        Associates an existing client account and passengers to an open departure,
        strictly checking slot availability before persisting.
        """
        staff = require_assistant_or_admin(actor)
        validated_passengers = self._validate_passengers_list(passengers_data)
        self._verify_departure_slots(int(departure_id), len(validated_passengers))

        cleaned_email = (client_email or "").strip().lower()
        client_row = self.user_dao.find_by_email(cleaned_email)
        if not client_row:
            raise ValueError(f"No existe un cliente registrado con el correo '{cleaned_email}'.")
        if client_row["role"] != "client":
            raise ValueError("El correo indicado no corresponde a una cuenta de rol Cliente.")

        reservation_id = self.reservation_dao.create_atomic_reservation(
            user_id=int(client_row["id"]),
            departure_id=int(departure_id),
            passengers=[
                {"full_name": p.full_name, "document_id": p.document_id}
                for p in validated_passengers
            ],
            responsible_user_id=int(staff.id),
        )
        return self.get_reservation_detail(staff, reservation_id)

    def list_my_reservations(self, actor: User) -> List[Reservation]:
        user = require_authenticated(actor)
        rows = self.reservation_dao.list_by_user(int(user.id))
        return [self._map_reservation(row, include_progress=False) for row in rows]

    def list_all_reservations(self, actor: User) -> List[Reservation]:
        require_assistant_or_admin(actor)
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
        reservation = self._map_reservation(row, include_progress=False)
        reservation.cancel()

        return self.reservation_dao.cancel_atomic_reservation(int(reservation_id))
