"""
Servicio de Gestión de Destinos Turísticos.
Capa de Lógica de Negocio.
"""
from typing import List, Optional, Dict, Any
from ..modelos.destino import Destino
from ...persistencia.daos.destino_dao import DestinoDAO


class DestinoServicio:
    """Implementa las reglas de negocio para el CRUD completo de destinos turísticos."""

    def __init__(self, destino_dao: Optional[DestinoDAO] = None):
        self.dao = destino_dao or DestinoDAO()

    @staticmethod
    def _mapear_entidad(fila: Dict[str, Any]) -> Destino:
        """Convierte un registro de BD en una entidad Destino."""
        return Destino(
            id=fila["id"],
            name=fila["name"],
            description=fila.get("description") or "",
            base_cost=float(fila["base_cost"]),
            is_active=int(fila["is_active"])
        )

    def registrar_destino(self, name: str, base_cost: float, description: str = "") -> Destino:
        """
        Valida datos y unicidad de nombre, y persiste un nuevo destino turístico.
        """
        destino = Destino(name=name, description=description, base_cost=base_cost, is_active=1)

        if self.dao.buscar_por_nombre(destino.name):
            raise ValueError(f"Ya existe un destino registrado con el nombre '{destino.name}'.")

        destino_id = self.dao.crear(
            name=destino.name,
            base_cost=destino.base_cost,
            is_active=destino.is_active,
            description=destino.description
        )
        destino.id = destino_id
        return destino

    def listar_destinos(self, solo_activos: bool = True) -> List[Destino]:
        """Obtiene la lista de destinos mapeados a entidades de dominio."""
        filas = self.dao.listar_activos() if solo_activos else self.dao.listar_todos()
        return [self._mapear_entidad(f) for f in filas]

    def obtener_destino(self, destino_id: int) -> Optional[Destino]:
        """Consulta un destino específico por su ID."""
        fila = self.dao.buscar_por_id(destino_id)
        return self._mapear_entidad(fila) if fila else None

    def buscar_destinos(self, termino: str, solo_activos: bool = False) -> List[Destino]:
        """Busca destinos por coincidencia parcial en nombre o descripción."""
        if not termino or not termino.strip():
            return self.listar_destinos(solo_activos=solo_activos)
        filas = self.dao.buscar_por_termino(termino, solo_activos=solo_activos)
        return [self._mapear_entidad(f) for f in filas]

    def contar_paquetes_asociados(self, destino_id: int) -> int:
        """Retorna cuántos paquetes turísticos incluyen el destino indicado."""
        return self.dao.contar_paquetes_asociados(destino_id)

    def modificar_destino(
        self,
        destino_id: int,
        name: str,
        base_cost: float,
        is_active: int,
        description: Optional[str] = None
    ) -> bool:
        """
        Modifica un destino existente validando existencia, unicidad de nombre y reglas de negocio.
        """
        actual = self.dao.buscar_por_id(destino_id)
        if not actual:
            raise ValueError(f"No existe un destino turístico con ID {destino_id}.")

        desc_final = actual.get("description") or "" if description is None else description
        destino = Destino(
            id=destino_id,
            name=name,
            description=desc_final,
            base_cost=base_cost,
            is_active=is_active
        )

        # Validar que el nuevo nombre no colisione con otro destino distinto
        existente_mismo_nombre = self.dao.buscar_por_nombre(destino.name)
        if existente_mismo_nombre and existente_mismo_nombre["id"] != destino_id:
            raise ValueError(f"Ya existe otro destino registrado con el nombre '{destino.name}'.")

        return self.dao.actualizar(
            destino_id=destino.id,
            name=destino.name,
            base_cost=destino.base_cost,
            is_active=destino.is_active,
            description=destino.description
        )

    def desactivar_destino(self, destino_id: int) -> bool:
        """
        Retira un destino de futuras ofertas (soft-delete) conservando el historial
        de paquetes y viajes anteriores.
        """
        actual = self.dao.buscar_por_id(destino_id)
        if not actual:
            raise ValueError(f"No existe un destino turístico con ID {destino_id}.")
        if not actual["is_active"]:
            raise ValueError(f"El destino '{actual['name']}' ya se encuentra retirado/inactivo.")
        return self.dao.eliminar_logico(destino_id)

    def reactivar_destino(self, destino_id: int) -> bool:
        """Vuelve a habilitar un destino previamente retirado."""
        actual = self.dao.buscar_por_id(destino_id)
        if not actual:
            raise ValueError(f"No existe un destino turístico con ID {destino_id}.")
        if actual["is_active"]:
            raise ValueError(f"El destino '{actual['name']}' ya se encuentra activo.")
        return self.dao.reactivar(destino_id)

    def eliminar_destino(self, destino_id: int) -> bool:
        """
        Elimina físicamente un destino SOLO si no está asociado a ningún paquete.
        Si tiene paquetes asociados, bloquea el borrado físico para proteger el historial.
        """
        actual = self.dao.buscar_por_id(destino_id)
        if not actual:
            raise ValueError(f"No existe un destino turístico con ID {destino_id}.")

        asociados = self.dao.contar_paquetes_asociados(destino_id)
        if asociados > 0:
            raise ValueError(
                f"No se puede eliminar físicamente el destino '{actual['name']}' porque participa "
                f"en {asociados} paquete(s). Retírelo (desactívelo) para conservar el historial de viajes."
            )

        return self.dao.eliminar_fisico(destino_id)
