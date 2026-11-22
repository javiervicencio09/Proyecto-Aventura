"""
Modelo de Dominio: Paquete Turístico.
Capa de Lógica de Negocio.
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List
from .destino import Destino


@dataclass
class Paquete:
    name: str
    start_date: str
    end_date: str
    total_cost: float
    available_slots: int
    id: Optional[int] = None
    destinos: List[Destino] = field(default_factory=list)

    def __post_init__(self):
        self.validar()

    def validar(self):
        if not self.name or len(self.name.strip()) < 3:
            raise ValueError("El nombre del paquete debe tener al menos 3 caracteres.")
        if self.total_cost <= 0:
            raise ValueError("El costo total del paquete debe ser mayor a 0.")
        if self.available_slots < 0:
            raise ValueError("Los cupos disponibles no pueden ser negativos.")

        # Validar fechas
        try:
            inicio = datetime.strptime(self.start_date, "%Y-%m-%d")
            termino = datetime.strptime(self.end_date, "%Y-%m-%d")
            if termino < inicio:
                raise ValueError("La fecha de término no puede ser anterior a la fecha de inicio.")
        except ValueError as e:
            if "time data" in str(e):
                raise ValueError("Las fechas deben tener el formato AAAA-MM-DD (ej: 2026-12-01).")
            raise e

    @property
    def tiene_cupos(self) -> bool:
        return self.available_slots > 0

