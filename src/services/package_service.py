"""
Travel Package and Scheduled Departure Service (PackageService - Milestone 2).
Service Layer.
"""
from typing import Any, Dict, List, Optional
from ..domain.destination import Destination
from ..domain.itinerary_stop import ItineraryStop
from ..domain.package_departure import PackageDeparture
from ..domain.travel_package import TravelPackage
from ..domain.user import User
from ..persistence.daos.destination_dao import DestinationDAO
from ..persistence.daos.package_dao import PackageDAO
from .authorization import require_admin


class PackageService:
    """Implements Milestone 2 rules: ordered itineraries (>= 2 destinations) and scheduled departures."""

    def __init__(
        self,
        package_dao: Optional[PackageDAO] = None,
        destination_dao: Optional[DestinationDAO] = None,
    ) -> None:
        self.package_dao = package_dao or PackageDAO()
        self.destination_dao = destination_dao or DestinationDAO()

    @staticmethod
    def _map_stop(row: Dict[str, Any]) -> ItineraryStop:
        return ItineraryStop(
            id=int(row["stop_id"]) if row.get("stop_id") else None,
            package_id=int(row["package_id"]) if row.get("package_id") else None,
            destination_id=int(row["destination_id"]),
            visit_order=int(row["visit_order"]),
            destination_name=row.get("destination_name") or "",
            destination_country=row.get("destination_country") or "",
            base_cost=float(row.get("base_cost", 0.0)),
            is_destination_active=bool(int(row.get("is_destination_active", 1))),
        )

    @staticmethod
    def _map_departure(row: Dict[str, Any], package_name: str = "", itinerary_summary: str = "") -> PackageDeparture:
        return PackageDeparture(
            id=int(row["id"]),
            package_id=int(row["package_id"]),
            start_date=str(row["start_date"]),
            end_date=str(row["end_date"]),
            price=float(row["price"]),
            total_slots=int(row["total_slots"]),
            available_slots=int(row["available_slots"]),
            status=row["status"],
            package_name=row.get("package_name") or package_name,
            itinerary_summary=row.get("itinerary_summary") or itinerary_summary,
        )

    def _map_package(self, row: Dict[str, Any]) -> TravelPackage:
        stops = [self._map_stop(s) for s in row.get("stops", [])]
        pkg = TravelPackage(
            id=int(row["id"]),
            name=row["name"],
            description=row.get("description") or "",
            base_price=float(row["base_price"]),
            is_active=bool(int(row.get("is_active", 1))),
            stops=stops,
        )
        summary = pkg.build_itinerary_snapshot()
        pkg.departures = [
            self._map_departure(d, package_name=pkg.name, itinerary_summary=summary)
            for d in row.get("departures", [])
        ]
        return pkg

    def calculate_suggested_cost(self, destination_ids: List[int]) -> float:
        """Calculates the sum of base costs for the selected active destinations."""
        total = 0.0
        for dest_id in destination_ids:
            row = self.destination_dao.find_by_id(dest_id)
            if row and int(row["is_active"]):
                total += float(row["base_cost"])
        return total

    def create_package(
        self,
        actor: User,
        name: str,
        destination_ids: List[int],
        description: str = "",
        base_price: Optional[float] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        departure_price: Optional[float] = None,
        total_slots: Optional[int] = None,
    ) -> TravelPackage:
        """
        Creates a new TravelPackage combining AT LEAST 2 active destinations in visit order,
        and optionally schedules its initial departure in the same transaction. Requires Admin role.
        """
        require_admin(actor)

        if not destination_ids or len(destination_ids) < 2:
            raise ValueError("Un paquete turístico debe combinar al menos 2 destinos en un orden de visita.")

        if len(destination_ids) != len(set(int(d) for d in destination_ids)):
            raise ValueError("Un paquete turístico no puede repetir el mismo destino en su itinerario.")

        destinations: List[Destination] = []
        for dest_id in destination_ids:
            row = self.destination_dao.find_by_id(int(dest_id))
            if not row:
                raise ValueError(f"El destino con ID {dest_id} no existe.")
            if not int(row["is_active"]):
                raise ValueError(
                    f"El destino '{row['name']}' está retirado y no puede incluirse en nuevos paquetes."
                )
            destinations.append(
                Destination(
                    id=int(row["id"]),
                    name=row["name"],
                    country=row["country"],
                    description=row.get("description") or "",
                    base_cost=float(row["base_cost"]),
                    is_active=True,
                )
            )

        computed_cost = sum(d.base_cost for d in destinations)
        final_base_price = float(base_price) if (base_price is not None and float(base_price) > 0) else computed_cost

        package = TravelPackage(
            name=name,
            description=description,
            base_price=final_base_price,
            is_active=True,
        )
        for idx, dest in enumerate(destinations, start=1):
            package.add_stop(dest, visit_order=idx)
        package.validate_itinerary()

        initial_dep_payload: Optional[Dict[str, Any]] = None
        if start_date and end_date and total_slots is not None:
            dep_price = float(departure_price) if (departure_price is not None and float(departure_price) > 0) else final_base_price
            # Validate departure fields using domain entity (with temporary package_id=1)
            temp_dep = PackageDeparture(
                package_id=1,
                start_date=start_date,
                end_date=end_date,
                price=dep_price,
                total_slots=int(total_slots),
            )
            initial_dep_payload = {
                "start_date": temp_dep.start_date,
                "end_date": temp_dep.end_date,
                "price": temp_dep.price,
                "total_slots": temp_dep.total_slots,
                "available_slots": temp_dep.available_slots,
            }

        package_id = self.package_dao.create_package(
            name=package.name,
            base_price=package.base_price,
            destination_ids=[int(d.id) for d in destinations if d.id is not None],
            description=package.description,
            is_active=package.is_active,
            initial_departure=initial_dep_payload,
        )
        created = self.get_package_detail(package_id)
        assert created is not None
        return created

    def schedule_departure(
        self,
        actor: User,
        package_id: int,
        start_date: str,
        end_date: str,
        total_slots: int,
        price: Optional[float] = None,
    ) -> PackageDeparture:
        """
        Schedules a new departure date for an existing active package with independent
        price and capacity. Requires Admin role.
        """
        require_admin(actor)
        pkg_row = self.package_dao.find_by_id(package_id)
        if not pkg_row:
            raise ValueError(f"No existe un paquete turístico con ID {package_id}.")
        if not int(pkg_row.get("is_active", 1)):
            raise ValueError(f"El paquete '{pkg_row['name']}' se encuentra inactivo.")

        final_price = float(price) if (price is not None and float(price) > 0) else float(pkg_row["base_price"])
        departure = PackageDeparture(
            package_id=int(package_id),
            start_date=start_date,
            end_date=end_date,
            price=final_price,
            total_slots=int(total_slots),
            package_name=pkg_row["name"],
        )
        departure.id = self.package_dao.create_departure(
            package_id=departure.package_id,
            start_date=departure.start_date,
            end_date=departure.end_date,
            price=departure.price,
            total_slots=departure.total_slots,
            available_slots=departure.available_slots,
            status=departure.status,
        )
        return departure

    def list_packages(self, only_active: bool = False) -> List[TravelPackage]:
        """Lists packages with their ordered stops and scheduled departures."""
        rows = self.package_dao.list_all(only_active=only_active)
        return [self._map_package(row) for row in rows]

    def get_package_detail(self, package_id: int) -> Optional[TravelPackage]:
        """Returns a package with its ordered itinerary stops and all departures."""
        row = self.package_dao.find_by_id(package_id)
        return self._map_package(row) if row else None

    def list_available_departures(self, package_id: Optional[int] = None) -> List[PackageDeparture]:
        """Lists all open departures with available slots > 0."""
        rows = self.package_dao.list_departures(package_id=package_id, only_available=True)
        return [self._map_departure(row) for row in rows]

    def list_departures_by_package(self, package_id: int) -> List[PackageDeparture]:
        """Lists all departures (open, closed, cancelled) for a specific package."""
        rows = self.package_dao.list_departures(package_id=package_id, only_available=False)
        return [self._map_departure(row) for row in rows]

    def get_departure_detail(self, departure_id: int) -> Optional[PackageDeparture]:
        """Fetches a single scheduled departure with its package name and itinerary summary."""
        row = self.package_dao.find_departure_by_id(departure_id)
        if not row:
            return None
        stops = [self._map_stop(s) for s in row.get("stops", [])]
        summary = " -> ".join(s.formatted_label for s in stops)
        return self._map_departure(row, itinerary_summary=summary)
