"""
Capa de Persistencia:
Responsable de la conexión y comunicación directa con la base de datos (SQLite o MySQL).
"""
from .conexion import abrir_conexion, cerrar_conexion, obtener_motor, marcador_sql, ConexionError
from .base_datos import inicializar_base_datos, poblar_datos_semilla

__all__ = [
    "abrir_conexion",
    "cerrar_conexion",
    "obtener_motor",
    "marcador_sql",
    "ConexionError",
    "inicializar_base_datos",
    "poblar_datos_semilla",
]

