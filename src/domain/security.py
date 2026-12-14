"""
Security and Cryptography Utilities.
Domain Layer.

Implements secure password hashing using PBKDF2-HMAC-SHA256 with random 16-byte
cryptographic salts via Python's official standard libraries (hashlib, secrets).
All user-facing validation messages are returned in Spanish.
"""
import hashlib
import re
import secrets
from typing import Tuple

PBKDF2_ITERATIONS = 100_000
HASH_ALGORITHM = "sha256"


def hash_password(password: str) -> str:
    """
    Generates a salted PBKDF2-HMAC-SHA256 hash for a plain-text password.
    Output format: 'pbkdf2:sha256:iterations$salt_hex$hash_hex'.
    """
    if not password:
        raise ValueError("La contraseña no puede estar vacía.")

    salt = secrets.token_bytes(16)
    derived_key = hashlib.pbkdf2_hmac(
        HASH_ALGORITHM,
        password.encode("utf-8"),
        salt,
        PBKDF2_ITERATIONS,
    )
    return f"pbkdf2:{HASH_ALGORITHM}:{PBKDF2_ITERATIONS}${salt.hex()}${derived_key.hex()}"


def verify_password(password: str, password_hash: str) -> bool:
    """
    Verifies a plain-text password against a stored PBKDF2 hash using
    constant-time comparison (secrets.compare_digest) to prevent timing attacks.
    """
    if not password or not password_hash:
        return False

    try:
        header, salt_hex, key_hex = password_hash.split("$")
        prefix, algorithm, iter_str = header.split(":")
        if prefix != "pbkdf2":
            return False
        iterations = int(iter_str)
        salt = bytes.fromhex(salt_hex)
        expected_key = bytes.fromhex(key_hex)

        computed_key = hashlib.pbkdf2_hmac(
            algorithm,
            password.encode("utf-8"),
            salt,
            iterations,
        )
        return secrets.compare_digest(computed_key, expected_key)
    except Exception:
        return False


def validate_email_format(email: str) -> bool:
    """Validates standard email format."""
    if not email:
        return False
    pattern = r"^[\w\.-]+@([\w-]+\.)+[\w-]{2,10}$"
    return bool(re.match(pattern, email.strip()))


def validate_password_strength(password: str) -> Tuple[bool, str]:
    """
    Checks minimum password security rules:
    - At least 8 characters
    - At least one uppercase letter
    - At least one lowercase letter
    - At least one digit or special symbol
    """
    if not password or len(password) < 8:
        return False, "La contraseña debe tener al menos 8 caracteres."
    if not any(ch.isupper() for ch in password):
        return False, "La contraseña debe contener al menos una letra mayúscula."
    if not any(ch.islower() for ch in password):
        return False, "La contraseña debe contener al menos una letra minúscula."
    if not any(ch.isdigit() or not ch.isalnum() for ch in password):
        return False, "La contraseña debe contener al menos un número o carácter especial."
    return True, "Contraseña válida."
