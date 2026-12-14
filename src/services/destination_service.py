"""
Destination Management Service (DestinationService - Milestone 1).
Service Layer.
"""
from typing import Any, Dict, List, Optional
from ..domain.destination import Destination
from ..domain.user import User
from ..persistence.daos.destination_dao import DestinationDAO
from .authorization import require_admin


class DestinationService:
    """Implements Milestone 1 business rules and CRUD operations for tourist destinations."""

    def __init__(self, destination_dao: Optional[DestinationDAO] = None) -> None:
        self.destination_dao = destination_dao or DestinationDAO()

    @staticmethod
    def _map_destination(row: Dict[str, Any]) -> Destination:
        return Destination(
            id=int(row["id"]),
            name=row["name"],
            country=row["country"],
            description=row.get("description") or "",
            base_cost=float(row["base_cost"]),
            is_active=bool(int(row["is_active"])),
        )

    def create_destination(
        self,
        actor: User,
        name: str,
        country: str,
        base_cost: float,
        description: str = "",
    ) -> Destination:
        """Creates a new destination after verifying admin permissions and uniqueness."""
        require_admin(actor)
        destination = Destination(
            name=name,
            country=country,
            base_cost=base_cost,
            description=description,
            is_active=True,
        )
        if self.destination_dao.find_by_name(destination.name):
            raise ValueError(f"Ya existe un destino registrado con el nombre '{destination.name}'.")

        destination.id = self.destination_dao.create(
            name=destination.name,
            country=destination.country,
            base_cost=destination.base_cost,
            is_active=destination.is_active,
            description=destination.description,
        )
        return destination

    def list_destinations(self, only_active: bool = True) -> List[Destination]:
        """Lists active or all destinations mapped to domain entities."""
        rows = self.destination_dao.list_active() if only_active else self.destination_dao.list_all()
        return [self._map_destination(row) for row in rows]

    def get_destination(self, destination_id: int) -> Optional[Destination]:
        """Fetches a single destination by ID."""
        row = self.destination_dao.find_by_id(destination_id)
        return self._map_destination(row) if row else None

    def search_destinations(self, term: str, only_active: bool = False) -> List[Destination]:
        """Searches destinations matching name, country, or description."""
        if not term or not term.strip():
            return self.list_destinations(only_active=only_active)
        rows = self.destination_dao.search_by_term(term, only_active=only_active)
        return [self._map_destination(row) for row in rows]

    def count_associated_packages(self, destination_id: int) -> int:
        """Returns how many packages reference this destination in their itinerary."""
        return self.destination_dao.count_associated_packages(destination_id)

    def update_destination(
        self,
        actor: User,
        destination_id: int,
        name: str,
        country: str,
        base_cost: float,
        is_active: Optional[bool] = None,
        description: Optional[str] = None,
    ) -> bool:
        """Updates an existing destination. Requires Administrator permissions."""
        require_admin(actor)
        current = self.destination_dao.find_by_id(destination_id)
        if not current:
            raise ValueError(f"No existe un destino turístico con ID {destination_id}.")

        final_active = bool(int(current["is_active"])) if is_active is None else bool(is_active)
        final_desc = (current.get("description") or "") if description is None else description

        updated = Destination(
            id=int(destination_id),
            name=name,
            country=country,
            description=final_desc,
            base_cost=base_cost,
            is_active=final_active,
        )

        collision = self.destination_dao.find_by_name(updated.name)
        if collision and int(collision["id"]) != int(destination_id):
            raise ValueError(f"Ya existe otro destino registrado con el nombre '{updated.name}'.")

        return self.destination_dao.update(
            destination_id=int(destination_id),
            name=updated.name,
            country=updated.country,
            base_cost=updated.base_cost,
            is_active=updated.is_active,
            description=updated.description,
        )

    def retire_destination(self, actor: User, destination_id: int) -> bool:
        """
        Logically retires a destination (is_active = 0) so it is excluded from new packages
        while preserving historical packages and past reservations. Requires Admin role.
        """
        require_admin(actor)
        destination = self.get_destination(destination_id)
        if not destination:
            raise ValueError(f"No existe un destino turístico con ID {destination_id}.")
        if not destination.is_active:
            raise ValueError(f"El destino '{destination.name}' ya se encuentra retirado.")

        destination.retire()
        return self.destination_dao.set_active_state(destination_id, destination.is_active)

    def reactivate_destination(self, actor: User, destination_id: int) -> bool:
        """Re-enables a previously retired destination. Requires Admin role."""
        require_admin(actor)
        destination = self.get_destination(destination_id)
        if not destination:
            raise ValueError(f"No existe un destino turístico con ID {destination_id}.")
        if destination.is_active:
            raise ValueError(f"El destino '{destination.name}' ya se encuentra activo.")

        destination.reactivate()
        return self.destination_dao.set_active_state(destination_id, destination.is_active)

    def delete_destination(self, actor: User, destination_id: int) -> bool:
        """
        Physically deletes a destination ONLY if no packages reference it.
        Blocks physical deletion if associated packages exist to protect trip history.
        """
        require_admin(actor)
        destination = self.get_destination(destination_id)
        if not destination:
            raise ValueError(f"No existe un destino turístico con ID {destination_id}.")

        associated = self.destination_dao.count_associated_packages(destination_id)
        if associated > 0:
            raise ValueError(
                f"No se puede eliminar físicamente el destino '{destination.name}' porque participa en "
                f"{associated} paquete(s). Retírelo para conservar el historial de viajes anteriores."
            )

        return self.destination_dao.delete_physical(destination_id)
