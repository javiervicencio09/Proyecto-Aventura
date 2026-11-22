"""
Modelo de Dominio: Usuario.
Capa de Lógica de Negocio.
"""
from dataclasses import dataclass
from typing import Optional
from ..seguridad import validar_formato_email


@dataclass
class Usuario:
    full_name: str
    email: str
    password_hash: str
    role: str = "cliente"
    id: Optional[int] = None
    created_at: Optional[str] = None

    def __post_init__(self):
        self.validar()

    def validar(self):
        if not self.full_name or len(self.full_name.strip()) < 3:
            raise ValueError("El nombre completo debe tener al menos 3 caracteres.")
        if not validar_formato_email(self.email):
            raise ValueError(f"Formato de correo electrónico inválido: '{self.email}'.")
        roles_validos = ("admin", "cliente", "operador")
        if self.role.lower() not in roles_validos:
            raise ValueError(f"Rol inválido: '{self.role}'. Debe ser uno de {roles_validos}.")

    @property
    def es_admin(self) -> bool:
        return self.role.lower() == "admin"

