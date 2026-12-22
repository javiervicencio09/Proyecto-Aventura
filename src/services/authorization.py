from typing import Optional
from ..domain.exceptions import PermissionDeniedError
from ..domain.user import User

def require_authenticated(actor: Optional[User]) -> User:
    if actor is None or actor.id is None or actor.id <= 0:
        raise PermissionDeniedError("Acceso denegado: debe iniciar sesión para realizar esta acción.")
    return actor

def require_admin(actor: Optional[User]) -> User:
    user = require_authenticated(actor)
    if not user.is_admin():
        raise PermissionDeniedError(
            "Acceso denegado: esta operación está reservada exclusivamente para Administradores."
        )
    return user

def require_assistant_or_admin(actor: Optional[User]) -> User:
    user = require_authenticated(actor)
    if not user.can_manage_trips():
        raise PermissionDeniedError(
            "Acceso denegado: esta operación requiere rol de Asistente de Viajes o Administrador."
        )
    return user

def require_owner_or_admin(actor: Optional[User], owner_user_id: int) -> User:
    user = require_authenticated(actor)
    if not user.can_manage_trips() and int(user.id) != int(owner_user_id):
        raise PermissionDeniedError(
            "Acceso denegado: no tiene permisos para acceder o modificar registros de otro cliente."
        )
    return user
