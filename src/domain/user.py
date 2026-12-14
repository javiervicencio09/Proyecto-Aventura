"""
Domain Entity: User.
Domain Layer.
Supports strictly the two roles of the system: 'admin' and 'client'.
"""
from dataclasses import dataclass
from typing import Optional
from .security import validate_email_format, verify_password as check_password_hash

VALID_ROLES = ("admin", "client")


@dataclass
class User:
    full_name: str
    email: str
    password_hash: str
    role: str = "client"
    id: Optional[int] = None
    created_at: Optional[str] = None

    def __post_init__(self) -> None:
        self.full_name = (self.full_name or "").strip()
        self.email = (self.email or "").strip().lower()
        self.role = (self.role or "client").strip().lower()
        self.validate()

    def validate(self) -> None:
        if not self.full_name or len(self.full_name) < 3:
            raise ValueError("El nombre completo debe tener al menos 3 caracteres.")
        if not validate_email_format(self.email):
            raise ValueError(f"Formato de correo electrónico inválido: '{self.email}'.")
        if not self.password_hash or not self.password_hash.strip():
            raise ValueError("El hash de contraseña es obligatorio.")
        if self.role not in VALID_ROLES:
            raise ValueError(
                f"Rol inválido: '{self.role}'. Los roles permitidos son: {', '.join(VALID_ROLES)}."
            )

    def verify_password(self, plain_password: str) -> bool:
        """Checks whether plain_password matches this user's stored cryptographic hash."""
        return check_password_hash(plain_password, self.password_hash)

    def is_admin(self) -> bool:
        """Returns True if the user holds Administrator privileges."""
        return self.role == "admin"

    @property
    def role_label(self) -> str:
        """Spanish label for user-facing display."""
        return "ADMINISTRADOR" if self.is_admin() else "CLIENTE"
