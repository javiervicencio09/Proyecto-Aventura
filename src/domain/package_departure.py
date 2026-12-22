from dataclasses import dataclass
from datetime import datetime
from typing import Optional

VALID_DEPARTURE_STATUSES = ("open", "closed", "completed", "cancelled")

DEPARTURE_STATUS_LABELS = {
    "open": "ABIERTA",
    "closed": "CERRADA",
    "completed": "FINALIZADA",
    "cancelled": "CANCELADA",
}

@dataclass
class PackageDeparture:
    package_id: int
    start_date: str
    end_date: str
    price: float
    total_slots: int
    available_slots: Optional[int] = None
    status: str = "open"
    id: Optional[int] = None
    package_name: str = ""
    itinerary_summary: str = ""

    def __post_init__(self) -> None:
        self.package_id = int(self.package_id)
        self.start_date = (self.start_date or "").strip()
        self.end_date = (self.end_date or "").strip()
        self.price = float(self.price)
        self.total_slots = int(self.total_slots)
        if self.available_slots is None:
            self.available_slots = self.total_slots
        else:
            self.available_slots = int(self.available_slots)
        self.status = (self.status or "open").strip().lower()
        self.validate()

    def validate(self) -> None:
        if self.package_id <= 0:
            raise ValueError("El identificador del paquete es obligatorio para programar una salida.")
        if self.price <= 0:
            raise ValueError("El precio de la salida debe ser mayor a 0.")
        if self.total_slots <= 0:
            raise ValueError("La capacidad total de cupos debe ser mayor a 0.")
        if self.available_slots < 0 or self.available_slots > self.total_slots:
            raise ValueError("Los cupos disponibles deben estar entre 0 y la capacidad total.")
        if self.status not in VALID_DEPARTURE_STATUSES:
            raise ValueError(
                f"Estado de salida inválido: '{self.status}'. Valores permitidos: {VALID_DEPARTURE_STATUSES}."
            )

        try:
            start_dt = datetime.strptime(self.start_date, "%Y-%m-%d")
            end_dt = datetime.strptime(self.end_date, "%Y-%m-%d")
        except ValueError:
            raise ValueError("Las fechas de la salida deben tener formato AAAA-MM-DD (ej: 2026-12-05).")

        if end_dt < start_dt:
            raise ValueError("La fecha de término no puede ser anterior a la fecha de inicio.")

    def has_availability(self, requested_slots: int = 1) -> bool:
        """Checks whether this departure is open and has at least requested_slots available."""
        return (
            self.status == "open"
            and int(requested_slots) >= 1
            and self.available_slots >= int(requested_slots)
        )

    def deduct_slots(self, quantity: int) -> None:
        """Deducts slots for a confirmed reservation and closes departure if capacity reaches 0."""
        qty = int(quantity)
        if qty < 1:
            raise ValueError("La cantidad de cupos a descontar debe ser al menos 1.")
        if not self.has_availability(qty):
            raise ValueError(
                f"Cupos insuficientes en la salida: solicitó {qty} y quedan {self.available_slots} disponible(s)."
            )
        self.available_slots -= qty
        if self.available_slots == 0:
            self.status = "closed"

    def restore_slots(self, quantity: int) -> None:
        """Restores slots when a reservation is cancelled."""
        qty = int(quantity)
        if qty < 1:
            raise ValueError("La cantidad de cupos a restituir debe ser al menos 1.")
        if self.available_slots + qty > self.total_slots:
            raise ValueError("No se pueden restituir más cupos que la capacidad total de la salida.")
        self.available_slots += qty
        if self.status == "closed" and self.available_slots > 0:
            self.status = "open"

    def finalize(self) -> None:
        """Marks the departure as completed once all itinerary destinations are finalized."""
        if self.status == "cancelled":
            raise ValueError("No se puede finalizar una salida cancelada.")
        if self.status == "completed":
            raise ValueError("Esta salida ya se encuentra finalizada.")
        self.status = "completed"

    @property
    def status_label(self) -> str:
        return DEPARTURE_STATUS_LABELS.get(self.status, self.status.upper())
