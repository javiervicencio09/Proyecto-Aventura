"""
Modelo de Dominio: Reserva.
Capa de Lógica de Negocio.
"""
from dataclasses import dataclass
from typing import Optional


@dataclass
class Reserva:
    user_id: int
    package_id: int
    total_paid: float
    status: str = "confirmada"
    id: Optional[int] = None
    reservation_date: Optional[str] = None
    paquete_nombre: Optional[str] = None
    usuario_nombre: Optional[str] = None

    def __post_init__(self):
        self.validar()

    def validar(self):
        if self.user_id <= 0:
            raise ValueError("El identificador de usuario es obligatorio.")
        if self.package_id <= 0:
            raise ValueError("El identificador de paquete es obligatorio.")
        if self.total_paid < 0:
            raise ValueError("El monto pagado no puede ser negativo.")
        estados_validos = ("confirmada", "pendiente", "cancelada")
        if self.status.lower() not in estados_validos:
            raise ValueError(f"Estado de reserva inválido: '{self.status}'. Debe ser uno de {estados_validos}.")

