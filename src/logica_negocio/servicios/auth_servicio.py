"""
Servicio de Autenticación y Cuentas de Usuario.
Capa de Lógica de Negocio.
"""
from typing import Optional, Dict, Any
from ..seguridad import hashear_password, verificar_password, validar_fortaleza_password
from ..modelos.usuario import Usuario
from ...persistencia.daos.usuario_dao import UsuarioDAO


class AuthServicio:
    """Gestiona el registro seguro, login y validación de sesiones de usuario."""

    def __init__(self, usuario_dao: Optional[UsuarioDAO] = None):
        self.dao = usuario_dao or UsuarioDAO()

    def registrar_usuario(self, full_name: str, email: str, password: str, role: str = "cliente") -> Usuario:
        """
        Valida los datos y requisitos de seguridad, hashea la contraseña
        y persiste el nuevo usuario a través del DAO.
        """
        # Validación de reglas de negocio para la contraseña
        es_valida, msg = validar_fortaleza_password(password)
        if not es_valida:
            raise ValueError(msg)

        # Verificar si el correo ya está registrado
        if self.dao.buscar_por_email(email):
            raise ValueError(f"El correo electrónico '{email}' ya se encuentra registrado.")

        # Hasheo seguro
        password_hash = hashear_password(password)

        # Crear y validar entidad de dominio
        usuario = Usuario(
            full_name=full_name.strip(),
            email=email.strip().lower(),
            password_hash=password_hash,
            role=role.strip().lower()
        )

        user_id = self.dao.crear(
            full_name=usuario.full_name,
            email=usuario.email,
            password_hash=usuario.password_hash,
            role=usuario.role
        )
        usuario.id = user_id
        return usuario

    def autenticar(self, email: str, password: str) -> Optional[Usuario]:
        """
        Autentica un usuario verificando su email y el hash seguro de su contraseña.
        Retorna la instancia de Usuario si las credenciales son válidas, o None si no coinciden.
        """
        if not email or not password:
            return None

        registro = self.dao.buscar_por_email(email)
        if not registro:
            return None

        if not verificar_password(password, registro["password_hash"]):
            return None

        return Usuario(
            id=registro["id"],
            full_name=registro["full_name"],
            email=registro["email"],
            password_hash=registro["password_hash"],
            role=registro["role"],
            created_at=registro.get("created_at")
        )

