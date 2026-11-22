"""
Servicio de Gestión de Destinos Turísticos.
Capa de Lógica de Negocio.
"""
from typing import List, Optional
from ..modelos.destino import Destino
from ...persistencia.daos.destino_dao import DestinoDAO


class DestinoServicio:
    """Implementa las reglas de negocio para la gestión de destinos turísticos."""

    def __init__(self, destino_dao: Optional[DestinoDAO] = None):
        self.dao = destino_dao or DestinoDAO()

    def registrar_destino(self, name: str, base_cost: float) -> Destino:
        """Crea y persiste un nuevo destino turístico."""
        destino = Destino(name=name, base_cost=base_cost, is_active=1)
        destino_id = self.dao.crear(destino.name, destino.base_cost, destino.is_active)
        destino.id = destino_id
        return destino

    def listar_destinos(self, solo_activos: bool = True) -> List[Destino]:
        """Obtiene la lista de destinos mapeados a entidades de dominio."""
        filas = self.dao.listar_activos() if solo_activos else self.dao.listar_todos()
        return [
            Destino(
                id=f["id"],
                name=f["name"],
                base_cost=float(f["base_cost"]),
                is_active=int(f["is_active"])
            )
            for f in filas
        ]

    def modificar_destino(self, destino_id: int, name: str, base_cost: float, is_active: int) -> bool:
        """Modifica un destino existente verificando sus reglas de negocio."""
        destino = Destino(name=name, base_cost=base_cost, is_active=is_active, id=destino_id)
        return self.dao.actualizar(destino.id, destino.name, destino.base_cost, destino.is_active)

    def desactivar_destino(self, destino_id: int) -> bool:
        """Desactiva un destino turístico."""
        return self.dao.eliminar_logico(destino_id)

