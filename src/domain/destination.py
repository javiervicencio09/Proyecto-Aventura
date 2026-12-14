"""
Domain Entity: Destination (Milestone 1 - Master Table).
Domain Layer.
"""
from dataclasses import dataclass
from typing import Optional


@dataclass
class Destination:
    name: str
    country: str
    base_cost: float
    description: str = ""
    is_active: bool = True
    id: Optional[int] = None

    def __post_init__(self) -> None:
        self.name = (self.name or "").strip()
        self.country = (self.country or "").strip()
        self.description = (self.description or "").strip()
        self.base_cost = float(self.base_cost)
        self.is_active = bool(int(self.is_active)) if isinstance(self.is_active, (int, bool)) else bool(self.is_active)
        self.validate()

    def validate(self) -> None:
        if not self.name or len(self.name) < 3:
            raise ValueError("El nombre del destino turístico debe tener al menos 3 caracteres.")
        if len(self.name) > 120:
            raise ValueError("El nombre del destino turístico no puede superar los 120 caracteres.")
        if not self.country or len(self.country) < 2:
            raise ValueError("El país del destino es obligatorio y debe tener al menos 2 caracteres.")
        if len(self.country) > 80:
            raise ValueError("El país del destino no puede superar los 80 caracteres.")
        if self.base_cost <= 0:
            raise ValueError("El costo base del destino debe ser mayor a 0.")

    def retire(self) -> None:
        """Retires the destination from future packages while preserving historical records."""
        self.is_active = False

    def reactivate(self) -> None:
        """Re-enables a previously retired destination."""
        self.is_active = True

    @property
    def status_label(self) -> str:
        """Spanish status label for user-facing output."""
        return "ACTIVO" if self.is_active else "RETIRADO"
