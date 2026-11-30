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
    description: str = ""

    def __post_init__(self):
        self.name = (self.name or "").strip()
        self.description = (self.description or "").strip()
        self.validar()

    def validar(self):
        if not self.name or len(self.name) < 3:
            raise ValueError("El nombre del destino turístico debe tener al menos 3 caracteres.")
        if len(self.name) > 120:
            raise ValueError("El nombre del destino turístico no puede superar los 120 caracteres.")
        if self.base_cost <= 0:
            raise ValueError("El costo base del destino debe ser mayor a 0.")
        if self.is_active not in (0, 1):
            raise ValueError("El estado del destino debe ser activo (1) o inactivo (0).")

    @property
    def activo(self) -> bool:
        return bool(self.is_active)
