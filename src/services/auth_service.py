from typing import Any, Dict, List, Optional
from ..domain.security import hash_password, validate_password_strength
from ..domain.user import User
from ..persistence.connection import get_engine
from ..persistence.daos.user_dao import UserDAO
from .authorization import require_admin, require_assistant_or_admin

class AuthService:
    """Manages secure client registration, login verification, and admin user queries."""

    def __init__(self, user_dao: Optional[UserDAO] = None) -> None:
        self.user_dao = user_dao or UserDAO()

    @staticmethod
    def _map_user(row: Dict[str, Any]) -> User:
        return User(
            id=int(row["id"]),
            full_name=row["full_name"],
            email=row["email"],
            password_hash=row["password_hash"],
            role=row["role"],
            created_at=str(row["created_at"]) if row.get("created_at") else None,
        )

    @staticmethod
    def get_active_database_engine() -> str:
        return get_engine()

    def register_client(self, full_name: str, email: str, password: str) -> User:
        """
        Validates strength rules, hashes password with PBKDF2-HMAC-SHA256,
        and persists a new user strictly under the 'client' role.
        """
        is_valid, message = validate_password_strength(password)
        if not is_valid:
            raise ValueError(message)

        if self.user_dao.find_by_email(email):
            raise ValueError(f"El correo electrónico '{email}' ya se encuentra registrado.")

        pwd_hash = hash_password(password)
        user = User(
            full_name=full_name,
            email=email,
            password_hash=pwd_hash,
            role="client",
        )
        user.id = self.user_dao.create(
            full_name=user.full_name,
            email=user.email,
            password_hash=user.password_hash,
            role="client",
        )
        return user

    def create_admin(self, actor: User, full_name: str, email: str, password: str) -> User:
        """Allows an existing Administrator to register another Administrator account."""
        require_admin(actor)
        is_valid, message = validate_password_strength(password)
        if not is_valid:
            raise ValueError(message)
        if self.user_dao.find_by_email(email):
            raise ValueError(f"El correo electrónico '{email}' ya se encuentra registrado.")

        pwd_hash = hash_password(password)
        admin_user = User(
            full_name=full_name,
            email=email,
            password_hash=pwd_hash,
            role="admin",
        )
        admin_user.id = self.user_dao.create(
            full_name=admin_user.full_name,
            email=admin_user.email,
            password_hash=admin_user.password_hash,
            role="admin",
        )
        return admin_user

    def authenticate(self, email: str, password: str) -> Optional[User]:
        """Authenticates a user by email and constant-time PBKDF2 verification."""
        if not email or not password:
            return None

        row = self.user_dao.find_by_email(email)
        if not row:
            return None

        candidate = self._map_user(row)
        if not candidate.verify_password(password):
            return None
        return candidate

    def list_users(self, actor: User) -> List[User]:
        require_admin(actor)
        return [self._map_user(row) for row in self.user_dao.list_all()]

    def list_clients(self, actor: User) -> List[User]:
        require_assistant_or_admin(actor)
        return [
            self._map_user(row)
            for row in self.user_dao.list_all()
            if (row.get("role") or "").strip().lower() == "client"
        ]
