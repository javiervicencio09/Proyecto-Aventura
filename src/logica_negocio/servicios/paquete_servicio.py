"""
Servicio de Gestión de Paquetes Turísticos.
Capa de Lógica de Negocio.
"""
from typing import List, Optional
from ..modelos.paquete import Paquete
from ..modelos.destino import Destino
from ...persistencia.daos.paquete_dao import PaqueteDAO
from ...persistencia.daos.destino_dao import DestinoDAO


class PaqueteServicio:
    """Implementa reglas de negocio para conformación y disponibilidad de paquetes turísticos."""

    def __init__(self, paquete_dao: Optional[PaqueteDAO] = None, destino_dao: Optional[DestinoDAO] = None):
        self.paquete_dao = paquete_dao or PaqueteDAO()
        self.destino_dao = destino_dao or DestinoDAO()

    def calcular_costo_base_destinos(self, destination_ids: List[int]) -> float:
        """Calcula el costo total acumulado sumando el costo base de los destinos seleccionados."""
        total = 0.0
        for d_id in destination_ids:
            dest = self.destino_dao.buscar_por_id(d_id)
            if dest and dest["is_active"]:
                total += float(dest["base_cost"])
        return total

    def crear_paquete(
        self,
        name: str,
        start_date: str,
        end_date: str,
        destination_ids: List[int],
        total_cost: Optional[float] = None,
        available_slots: int = 20
    ) -> Paquete:
        """
        Crea un paquete turístico asociando uno o más destinos.
        Si total_cost no se indica, se calcula como la suma de costos base de sus destinos.
        """
        if not destination_ids:
            raise ValueError("Un paquete turístico debe incluir al menos un destino.")

        # Verificar que todos los destinos existan y estén activos
        destinos_entidad = []
        for d_id in destination_ids:
            dest_data = self.destino_dao.buscar_por_id(d_id)
            if not dest_data or not dest_data["is_active"]:
                raise ValueError(f"El destino con ID {d_id} no existe o no está activo.")
            destinos_entidad.append(Destino(
                id=dest_data["id"],
                name=dest_data["name"],
                description=dest_data.get("description") or "",
                base_cost=float(dest_data["base_cost"]),
                is_active=dest_data["is_active"]
            ))

        costo_final = total_cost if (total_cost is not None and total_cost > 0) else sum(d.base_cost for d in destinos_entidad)

        paquete = Paquete(
            name=name,
            start_date=start_date,
            end_date=end_date,
            total_cost=costo_final,
            available_slots=available_slots,
            destinos=destinos_entidad
        )

        paquete_id = self.paquete_dao.crear(
            name=paquete.name,
            start_date=paquete.start_date,
            end_date=paquete.end_date,
            total_cost=paquete.total_cost,
            available_slots=paquete.available_slots,
            destination_ids=destination_ids
        )
        paquete.id = paquete_id
        return paquete

    def listar_paquetes(self, solo_con_cupos: bool = False) -> List[Paquete]:
        """Obtiene la lista de paquetes turísticos."""
        filas = self.paquete_dao.listar_con_cupos() if solo_con_cupos else self.paquete_dao.listar_todos()
        return [
            Paquete(
                id=f["id"],
                name=f["name"],
                start_date=str(f["start_date"]),
                end_date=str(f["end_date"]),
                total_cost=float(f["total_cost"]),
                available_slots=int(f["available_slots"])
            )
            for f in filas
        ]

    def obtener_detalle(self, paquete_id: int) -> Optional[Paquete]:
        """Retorna el paquete con su detalle de destinos asociados."""
        p_data = self.paquete_dao.buscar_por_id(paquete_id)
        if not p_data:
            return None

        destinos = [
            Destino(id=d["id"], name=d["name"], base_cost=float(d["base_cost"]))
            for d in p_data.get("destinos", [])
        ]
        return Paquete(
            id=p_data["id"],
            name=p_data["name"],
            start_date=str(p_data["start_date"]),
            end_date=str(p_data["end_date"]),
            total_cost=float(p_data["total_cost"]),
            available_slots=int(p_data["available_slots"]),
            destinos=destinos
        )

