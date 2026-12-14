"""
Domain Entity: ItineraryStop (package_destinations - Milestone 2).
Domain Layer.
"""
from dataclasses import dataclass
from typing import Optional


@dataclass
class ItineraryStop:
    destination_id: int
    visit_order: int
    package_id: Optional[int] = None
    id: Optional[int] = None
    destination_name: str = ""
    destination_country: str = ""
    base_cost: float = 0.0
    is_destination_active: bool = True

    def __post_init__(self) -> None:
        self.destination_id = int(self.destination_id)
        self.visit_order = int(self.visit_order)
        self.base_cost = float(self.base_cost)
        self.destination_name = (self.destination_name or "").strip()
        self.destination_country = (self.destination_country or "").strip()
        self.validate()

    def validate(self) -> None:
        if self.destination_id <= 0:
            raise ValueError("El identificador del destino en la parada debe ser mayor a 0.")
        if self.visit_order < 1:
            raise ValueError("El orden de visita debe ser mayor o igual a 1.")
        if self.base_cost < 0:
            raise ValueError("El costo base de referencia en la parada no puede ser negativo.")

    def change_order(self, new_order: int) -> None:
        """Updates the sequential visit order of this stop."""
        if int(new_order) < 1:
            raise ValueError("El nuevo orden de visita debe ser mayor o igual a 1.")
        self.visit_order = int(new_order)

    @property
    def formatted_label(self) -> str:
        if self.destination_country:
            return f"{self.visit_order}. {self.destination_name} ({self.destination_country})"
        return f"{self.visit_order}. {self.destination_name}"
