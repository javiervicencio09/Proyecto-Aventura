"""
Domain Entity: Passenger (reservation_passengers - Milestone 3).
Domain Layer.
"""
from dataclasses import dataclass
from typing import Optional

VALID_TRAVEL_STATUSES = ("pending", "traveling", "completed", "cancelled")

TRAVEL_STATUS_LABELS = {
    "pending": "PENDIENTE",
    "traveling": "VIAJANDO",
    "completed": "FINALIZADO",
    "cancelled": "CANCELADO",
}


@dataclass
class Passenger:
    full_name: str
    document_id: str
    travel_status: str = "pending"
    reservation_id: Optional[int] = None
    id: Optional[int] = None

    def __post_init__(self) -> None:
        self.full_name = (self.full_name or "").strip()
        self.document_id = (self.document_id or "").strip()
        self.travel_status = (self.travel_status or "pending").strip().lower()
        self.validate()

    def validate(self) -> None:
        if len(self.full_name) < 3:
            raise ValueError("El nombre completo del pasajero debe tener al menos 3 caracteres.")
        if len(self.document_id) < 5:
            raise ValueError("El documento de identidad (RUT o Pasaporte) debe tener al menos 5 caracteres.")
        if self.travel_status not in VALID_TRAVEL_STATUSES:
            raise ValueError(
                f"Estado de viaje inválido: '{self.travel_status}'. Valores permitidos: {VALID_TRAVEL_STATUSES}."
            )

    def update_status(self, new_status: str) -> None:
        """Updates the travel status of the passenger after validation."""
        cleaned = (new_status or "").strip().lower()
        if cleaned not in VALID_TRAVEL_STATUSES:
            raise ValueError(
                f"Estado de viaje inválido: '{new_status}'. Valores permitidos: {VALID_TRAVEL_STATUSES}."
            )
        self.travel_status = cleaned

    @property
    def status_label(self) -> str:
        return TRAVEL_STATUS_LABELS.get(self.travel_status, self.travel_status.upper())
