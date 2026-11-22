"""
Servicio de Gestión de Reservas.
Capa de Lógica de Negocio.
"""
from typing import List, Optional
from ..modelos.reserva import Reserva
from ...persistencia.daos.reserva_dao import ReservaDAO
from ...persistencia.daos.paquete_dao import PaqueteDAO
from ...persistencia.daos.usuario_dao import UsuarioDAO


class ReservaServicio:
    """Implementa reglas de negocio para la contratación y cancelación de reservas turísticas."""

    def __init__(
        self,
        reserva_dao: Optional[ReservaDAO] = None,
        paquete_dao: Optional[PaqueteDAO] = None,
        usuario_dao: Optional[UsuarioDAO] = None
    ):
        self.reserva_dao = reserva_dao or ReservaDAO()
        self.paquete_dao = paquete_dao or PaqueteDAO()
        self.usuario_dao = usuario_dao or UsuarioDAO()

    def realizar_reserva(self, user_id: int, package_id: int) -> Reserva:
        """
        Valida la disponibilidad de cupos, decrementa un cupo en el paquete
        y registra la reserva confirmada.
        """
        # 1. Verificar existencia de usuario
        usuario = self.usuario_dao.buscar_por_id(user_id)
        if not usuario:
            raise ValueError(f"El usuario con ID {user_id} no existe.")

        # 2. Verificar existencia del paquete y disponibilidad de cupos
        paquete = self.paquete_dao.buscar_por_id(package_id)
        if not paquete:
            raise ValueError(f"El paquete turístico con ID {package_id} no existe.")

        if paquete["available_slots"] <= 0:
            raise ValueError(f"No hay cupos disponibles para el paquete '{paquete['name']}'.")

        # 3. Disminuir cupo atómicamente
        descontado = self.paquete_dao.actualizar_cupos(package_id, delta=-1)
        if not descontado:
            raise ValueError("No se pudo reservar cupo; es posible que se hayan agotado recientemente.")

        # 4. Crear registro de reserva
        total_pagar = float(paquete["total_cost"])
        reserva = Reserva(
            user_id=user_id,
            package_id=package_id,
            total_paid=total_pagar,
            status="confirmada",
            paquete_nombre=paquete["name"],
            usuario_nombre=usuario["full_name"]
        )

        reserva_id = self.reserva_dao.crear(
            user_id=reserva.user_id,
            package_id=reserva.package_id,
            total_paid=reserva.total_paid,
            status=reserva.status
        )
        reserva.id = reserva_id
        return reserva

    def listar_reservas_usuario(self, user_id: int) -> List[Reserva]:
        """Retorna el listado de reservas realizadas por un usuario."""
        filas = self.reserva_dao.listar_por_usuario(user_id)
        return [
            Reserva(
                id=f["id"],
                user_id=f["user_id"],
                package_id=f["package_id"],
                total_paid=float(f["total_paid"]),
                status=f["status"],
                reservation_date=str(f["reservation_date"]),
                paquete_nombre=f.get("paquete_nombre")
            )
            for f in filas
        ]

    def listar_todas(self) -> List[Reserva]:
        """Retorna todas las reservas para el panel administrativo."""
        filas = self.reserva_dao.listar_todas()
        return [
            Reserva(
                id=f["id"],
                user_id=f["user_id"],
                package_id=f["package_id"],
                total_paid=float(f["total_paid"]),
                status=f["status"],
                reservation_date=str(f["reservation_date"]),
                paquete_nombre=f.get("paquete_nombre"),
                usuario_nombre=f.get("usuario_nombre")
            )
            for f in filas
        ]

    def cancelar_reserva(self, reserva_id: int) -> bool:
        """
        Cancela una reserva y reintegra el cupo al paquete correspondiente.
        """
        reserva = self.reserva_dao.buscar_por_id(reserva_id)
        if not reserva:
            raise ValueError(f"No existe reserva con ID {reserva_id}.")

        if reserva["status"] == "cancelada":
            raise ValueError("La reserva ya se encuentra cancelada.")

        # Actualizar estado a cancelada
        ok = self.reserva_dao.actualizar_estado(reserva_id, "cancelada")
        if ok:
            # Reintegrar cupo (+1)
            self.paquete_dao.actualizar_cupos(reserva["package_id"], delta=1)
            return True
        return False

