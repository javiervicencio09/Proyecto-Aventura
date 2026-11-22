"""
Modelo de Dominio: Destino Turístico.
Capa de Lógica de Negocio.
"""
from dataclasses import dataclass
from typing import Optional


@dataclass
class Destino:
    name: str
    base_cost: float
    is_active: int = 1
    id: Optional[int] = None

    def __post_init__(self):
        self.validar()

    def validar(self):
        if not self.name or len(self.name.strip()) < 3:
            raise ValueError("El nombre del destino turístico debe tener al menos 3 caracteres.")
        if self.base_cost < 0:
            raise ValueError("El costo base del destino no puede ser negativo.")

    @property
    def activo(self) -> bool:
        return bool(self.is_active)

