"""
Role-Based Access Control (RBAC) Guards.
Service Layer.

Enforces authentication and role authorization directly inside business services,
preventing unauthorized operations even if the presentation layer is bypassed.
"""
from typing import Optional
from ..domain.exceptions import PermissionDeniedError
from ..domain.user import User


def require_authenticated(actor: Optional[User]) -> User:
    """Ensures a valid authenticated user session is present."""
    if actor is None or actor.id is None or actor.id <= 0:
        raise PermissionDeniedError("Acceso denegado: debe iniciar sesión para realizar esta acción.")
    return actor


def require_admin(actor: Optional[User]) -> User:
    """Ensures the authenticated user holds Administrator permissions."""
    user = require_authenticated(actor)
    if not user.is_admin():
        raise PermissionDeniedError(
            "Acceso denegado: esta operación está reservada exclusivamente para Administradores."
        )
    return user


def require_owner_or_admin(actor: Optional[User], owner_user_id: int) -> User:
    """Ensures the actor is either the owner of the resource or an Administrator."""
    user = require_authenticated(actor)
    if not user.is_admin() and int(user.id) != int(owner_user_id):
        raise PermissionDeniedError(
            "Acceso denegado: no tiene permisos para acceder o modificar registros de otro cliente."
        )
    return user
