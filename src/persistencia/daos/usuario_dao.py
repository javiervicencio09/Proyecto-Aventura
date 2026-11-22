"""
DAO de Usuarios.
Capa de Persistencia.
Encapsula el acceso a la tabla 'users' utilizando consultas SQL parametrizadas.
"""
from datetime import datetime
from typing import Optional, Dict, Any, List
from ..conexion import abrir_conexion, cerrar_conexion, marcador_sql, ERRORES_BD, ERRORES_INTEGRIDAD


class UsuarioDAO:
    """Acceso a datos para entidades de usuario."""

    @staticmethod
    def buscar_por_email(email: str) -> Optional[Dict[str, Any]]:
        """Busca y retorna un registro de usuario según su email (normalizado en minúsculas)."""
        m = marcador_sql()
        sql = f"SELECT * FROM users WHERE LOWER(email) = LOWER({m}) LIMIT 1"
        conn = abrir_conexion()
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (email.strip(),))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            cursor.close()
            cerrar_conexion(conn)

    @staticmethod
    def buscar_por_id(usuario_id: int) -> Optional[Dict[str, Any]]:
        """Busca y retorna un registro de usuario según su ID."""
        m = marcador_sql()
        sql = f"SELECT * FROM users WHERE id = {m} LIMIT 1"
        conn = abrir_conexion()
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (usuario_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            cursor.close()
            cerrar_conexion(conn)

    @staticmethod
    def crear(full_name: str, email: str, password_hash: str, role: str = "cliente") -> int:
        """
        Inserta un nuevo usuario en la base de datos y retorna su ID generado.
        Lanza ValueError si el email ya existe.
        """
        m = marcador_sql()
        ahora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        sql = f"""
            INSERT INTO users (full_name, email, password_hash, role, created_at)
            VALUES ({m}, {m}, {m}, {m}, {m})
        """
        conn = abrir_conexion()
        cursor = conn.cursor()
        try:
            cursor.execute(sql, (full_name.strip(), email.strip().lower(), password_hash, role.strip().lower(), ahora))
            conn.commit()
            return cursor.lastrowid
        except ERRORES_INTEGRIDAD:
            conn.rollback()
            raise ValueError(f"Ya existe un usuario registrado con el correo: {email}")
        except ERRORES_BD as e:
            conn.rollback()
            raise RuntimeError(f"Error de base de datos al registrar usuario: {e}")
        finally:
            cursor.close()
            cerrar_conexion(conn)

    @staticmethod
    def listar_todos() -> List[Dict[str, Any]]:
        """Retorna la lista de todos los usuarios registrados."""
        sql = "SELECT id, full_name, email, role, created_at FROM users ORDER BY id ASC"
        conn = abrir_conexion()
        cursor = conn.cursor()
        try:
            cursor.execute(sql)
            rows = cursor.fetchall()
            return [dict(r) for r in rows]
        finally:
            cursor.close()
            cerrar_conexion(conn)

