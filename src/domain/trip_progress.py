"""
Domain Entity: TripProgress (trip_progress - Milestone 3).
Domain Layer.
Tracks a passenger's stage-by-stage progress across the package itinerary.
"""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

VALID_STAGE_STATUSES = ("pending", "in_progress", "completed")

STAGE_STATUS_LABELS = {
    "pending": "PENDIENTE",
    "in_progress": "EN CURSO",
    "completed": "COMPLETADA",
}


@dataclass
class TripProgress:
    reservation_id: int
    passenger_id: int
    package_destination_id: int
    updated_by_user_id: int
    stage_status: str = "pending"
    updated_at: Optional[str] = None
    notes: str = ""
    id: Optional[int] = None
    visit_order: Optional[int] = None
    stage_name: str = ""
    stage_country: str = ""
    passenger_name: str = ""
    responsible_name: str = ""

    def __post_init__(self) -> None:
        self.reservation_id = int(self.reservation_id)
        self.passenger_id = int(self.passenger_id)
        self.package_destination_id = int(self.package_destination_id)
        self.updated_by_user_id = int(self.updated_by_user_id)
        self.stage_status = (self.stage_status or "pending").strip().lower()
        self.notes = (self.notes or "").strip()
        self.validate()

    def validate(self) -> None:
        if self.reservation_id <= 0:
            raise ValueError("El identificador de reserva es obligatorio en el avance de viaje.")
        if self.passenger_id <= 0:
            raise ValueError("El identificador de pasajero es obligatorio en el avance de viaje.")
        if self.package_destination_id <= 0:
            raise ValueError("El identificador de etapa del itinerario es obligatorio.")
        if self.updated_by_user_id <= 0:
            raise ValueError("Debe indicarse el administrador responsable que registra el avance.")
        if self.stage_status not in VALID_STAGE_STATUSES:
            raise ValueError(
                f"Estado de etapa inválido: '{self.stage_status}'. Valores permitidos: {VALID_STAGE_STATUSES}."
            )

    def record_progress(self, new_status: str, updated_by_user_id: int, notes: str = "") -> None:
        """Updates stage status, responsible user, timestamp, and optional notes."""
        cleaned = (new_status or "").strip().lower()
        if cleaned not in VALID_STAGE_STATUSES:
            raise ValueError(
                f"Estado de etapa inválido: '{new_status}'. Valores permitidos: {VALID_STAGE_STATUSES}."
            )
        if int(updated_by_user_id) <= 0:
            raise ValueError("El usuario responsable de la actualización es inválido.")
        self.stage_status = cleaned
        self.updated_by_user_id = int(updated_by_user_id)
        self.notes = (notes or "").strip()
        self.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    @property
    def status_label(self) -> str:
        return STAGE_STATUS_LABELS.get(self.stage_status, self.stage_status.upper())
