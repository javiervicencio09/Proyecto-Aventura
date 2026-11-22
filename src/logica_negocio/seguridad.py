"""
Módulo de Seguridad y Criptografía.
Capa de Lógica de Negocio.

Implementa hashing seguro con PBKDF2-HMAC-SHA256 y sales criptográficas aleatorias
utilizando librerías estándar oficiales de Python (hashlib, secrets).
Cumple con los estándares de almacenamiento seguro de credenciales.
"""
import hashlib
import os
import re
import secrets
from typing import Tuple

ITERACIONES_PBKDF2 = 100_000
ALGORITMO = "sha256"


def hashear_password(password: str) -> str:
    """
    Genera un hash seguro para la contraseña provista utilizando una sal única aleatoria de 16 bytes.
    Retorna una cadena con formato: 'pbkdf2:sha256:iteraciones$sal_hex$hash_hex'.
    """
    if not password:
        raise ValueError("La contraseña no puede estar vacía.")

    salt = secrets.token_bytes(16)
    key = hashlib.pbkdf2_hmac(
        ALGORITMO,
        password.encode("utf-8"),
        salt,
        ITERACIONES_PBKDF2
    )
    salt_hex = salt.hex()
    key_hex = key.hex()
    return f"pbkdf2:{ALGORITMO}:{ITERACIONES_PBKDF2}${salt_hex}${key_hex}"


def verificar_password(password: str, hashed_str: str) -> bool:
    """
    Verifica si una contraseña en texto plano coincide con el hash almacenado.
    Utiliza comparación en tiempo constante (secrets.compare_digest) para mitigar ataques de temporización (timing attacks).
    """
    if not password or not hashed_str:
        return False

    try:
        header, salt_hex, key_hex = hashed_str.split("$")
        _, algo, iter_str = header.split(":")
        iteraciones = int(iter_str)
        salt = bytes.fromhex(salt_hex)
        hash_esperado = bytes.fromhex(key_hex)

        key_calculada = hashlib.pbkdf2_hmac(
            algo,
            password.encode("utf-8"),
            salt,
            iteraciones
        )
        return secrets.compare_digest(key_calculada, hash_esperado)
    except Exception:
        return False


def validar_formato_email(email: str) -> bool:
    """Valida si una cadena cumple con el formato estándar de correo electrónico."""
    patron = r"^[\w\.-]+@([\w-]+\.)+[\w-]{2,4}$"
    return bool(re.match(patron, email.strip())) if email else False


def validar_fortaleza_password(password: str) -> Tuple[bool, str]:
    """
    Verifica que la contraseña cumpla criterios mínimos de seguridad:
    - Al menos 8 caracteres
    - Al menos una letra mayúscula
    - Al menos una letra minúscula
    - Al menos un número o símbolo
    """
    if len(password) < 8:
        return False, "La contraseña debe tener al menos 8 caracteres."
    if not any(c.isupper() for c in password):
        return False, "La contraseña debe contener al menos una letra mayúscula."
    if not any(c.islower() for c in password):
        return False, "La contraseña debe contener al menos una letra minúscula."
    if not any(c.isdigit() or not c.isalnum() for c in password):
        return False, "La contraseña debe contener al menos un número o carácter especial."
    return True, "Contraseña válida."

