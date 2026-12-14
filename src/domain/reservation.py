"""
Domain Entity: Reservation (reservations - Milestone 3).
Domain Layer.
Preserves historical contracted price and itinerary snapshot, passengers, and trip progress.
"""
from dataclasses import dataclass, field
from typing import List, Optional
from .passenger import Passenger
from .trip_progress import TripProgress

VALID_RESERVATION_STATUSES = ("pending", "confirmed", "in_progress", "completed", "cancelled")

RESERVATION_STATUS_LABELS = {
    "pending": "PENDIENTE",
    "confirmed": "CONFIRMADA",
    "in_progress": "EN CURSO",
    "completed": "FINALIZADA",
    "cancelled": "CANCELADA",
}


@dataclass
class Reservation:
    user_id: int
    departure_id: int
    passenger_count: int
    unit_price_snapshot: float
    total_paid: float
    itinerary_snapshot: str
    status: str = "confirmed"
    responsible_user_id: Optional[int] = None
    id: Optional[int] = None
    reservation_date: Optional[str] = None
    package_id: Optional[int] = None
    package_name: str = ""
    user_name: str = ""
    user_email: str = ""
    responsible_name: str = ""
    start_date: str = ""
    end_date: str = ""
    passengers: List[Passenger] = field(default_factory=list)
    progress_records: List[TripProgress] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.user_id = int(self.user_id)
        self.departure_id = int(self.departure_id)
        self.passenger_count = int(self.passenger_count)
        self.unit_price_snapshot = float(self.unit_price_snapshot)
        self.total_paid = float(self.total_paid)
        self.itinerary_snapshot = (self.itinerary_snapshot or "").strip()
        self.status = (self.status or "confirmed").strip().lower()
        self.validate()

    def validate(self) -> None:
        if self.user_id <= 0:
            raise ValueError("El identificador del cliente titular es obligatorio.")
        if self.departure_id <= 0:
            raise ValueError("Debe seleccionarse una salida programada válida para la reserva.")
        if self.passenger_count < 1:
            raise ValueError("La reserva debe incluir al menos 1 pasajero.")
        if self.unit_price_snapshot <= 0:
            raise ValueError("El precio unitario contratado debe ser mayor a 0.")
        if self.total_paid < 0:
            raise ValueError("El monto total pagado no puede ser negativo.")
        if not self.itinerary_snapshot:
            raise ValueError("La reserva debe conservar el itinerario contratado.")
        if self.status not in VALID_RESERVATION_STATUSES:
            raise ValueError(
                f"Estado de reserva inválido: '{self.status}'. Valores permitidos: {VALID_RESERVATION_STATUSES}."
            )

    def confirm(self) -> None:
        """Marks the reservation as confirmed."""
        if self.status == "cancelled":
            raise ValueError("No se puede confirmar una reserva que ya fue cancelada.")
        self.status = "confirmed"

    def cancel(self) -> None:
        """Cancels an active reservation and marks all associated passengers as cancelled."""
        if self.status == "cancelled":
            raise ValueError("La reserva ya se encuentra cancelada.")
        if self.status == "completed":
            raise ValueError("No se puede cancelar una reserva cuyo viaje ya finalizó.")
        self.status = "cancelled"
        for passenger in self.passengers:
            passenger.update_status("cancelled")

    @property
    def status_label(self) -> str:
        return RESERVATION_STATUS_LABELS.get(self.status, self.status.upper())
