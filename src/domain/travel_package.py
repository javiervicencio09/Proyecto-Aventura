"""
Domain Entity: TravelPackage (packages - Milestone 2).
Domain Layer.
Combines at least two destinations in an explicit visit order and offers scheduled departures.
"""
from dataclasses import dataclass, field
from typing import List, Optional
from .destination import Destination
from .itinerary_stop import ItineraryStop
from .package_departure import PackageDeparture


@dataclass
class TravelPackage:
    name: str
    base_price: float
    description: str = ""
    is_active: bool = True
    id: Optional[int] = None
    stops: List[ItineraryStop] = field(default_factory=list)
    departures: List[PackageDeparture] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.name = (self.name or "").strip()
        self.description = (self.description or "").strip()
        self.base_price = float(self.base_price)
        self.is_active = bool(int(self.is_active)) if isinstance(self.is_active, (int, bool)) else bool(self.is_active)
        self.validate()

    def validate(self) -> None:
        if not self.name or len(self.name) < 3:
            raise ValueError("El nombre del paquete turístico debe tener al menos 3 caracteres.")
        if len(self.name) > 120:
            raise ValueError("El nombre del paquete turístico no puede superar los 120 caracteres.")
        if self.base_price <= 0:
            raise ValueError("El precio base del paquete debe ser mayor a 0.")

    def add_stop(self, destination: Destination, visit_order: int) -> ItineraryStop:
        """Adds an active destination at a specific visit order in the package itinerary."""
        if not destination.is_active:
            raise ValueError(f"El destino '{destination.name}' está retirado y no puede agregarse a nuevos paquetes.")
        if destination.id is None:
            raise ValueError("El destino debe estar registrado antes de agregarse a un paquete.")
        if any(s.destination_id == destination.id for s in self.stops):
            raise ValueError(f"El destino '{destination.name}' ya está incluido en el itinerario del paquete.")
        if any(s.visit_order == int(visit_order) for s in self.stops):
            raise ValueError(f"El orden de visita {visit_order} ya está ocupado en este paquete.")

        stop = ItineraryStop(
            package_id=self.id,
            destination_id=destination.id,
            visit_order=visit_order,
            destination_name=destination.name,
            destination_country=destination.country,
            base_cost=destination.base_cost,
            is_destination_active=destination.is_active,
        )
        self.stops.append(stop)
        self.stops.sort(key=lambda s: s.visit_order)
        return stop

    def get_itinerary(self) -> List[ItineraryStop]:
        """Returns the ordered list of itinerary stops."""
        return sorted(self.stops, key=lambda s: s.visit_order)

    def calculate_base_price(self) -> float:
        """Computes the base price as the sum of base costs of its itinerary stops."""
        return sum(stop.base_cost for stop in self.stops)

    def validate_itinerary(self) -> None:
        """
        Enforces Milestone 2 business rule:
        A travel package must combine AT LEAST TWO distinct destinations in sequential order.
        """
        if len(self.stops) < 2:
            raise ValueError("Un paquete turístico debe combinar al menos 2 destinos en un orden de visita.")

        dest_ids = [s.destination_id for s in self.stops]
        if len(dest_ids) != len(set(dest_ids)):
            raise ValueError("Un paquete turístico no puede repetir el mismo destino en su itinerario.")

        orders = sorted(s.visit_order for s in self.stops)
        expected = list(range(1, len(self.stops) + 1))
        if orders != expected:
            raise ValueError("El orden de visita de los destinos debe ser secuencial comenzando en 1.")

    def build_itinerary_snapshot(self) -> str:
        """Builds the immutable itinerary string stored in historical reservations."""
        ordered = self.get_itinerary()
        if not ordered:
            return "Itinerario sin paradas registradas"
        return " -> ".join(stop.formatted_label for stop in ordered)

    @property
    def total_available_slots(self) -> int:
        """Total available slots across all open departures of this package."""
        return sum(d.available_slots for d in self.departures if d.status == "open")

    @property
    def status_label(self) -> str:
        return "ACTIVO" if self.is_active else "INACTIVO"
