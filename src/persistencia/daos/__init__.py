"""
Módulo de DAOs (Data Access Objects).
Pertenece a la Capa de Persistencia.
Centraliza las operaciones CRUD contra las tablas de la base de datos.
"""
from .usuario_dao import UsuarioDAO
from .destino_dao import DestinoDAO
from .paquete_dao import PaqueteDAO
from .reserva_dao import ReservaDAO

__all__ = ["UsuarioDAO", "DestinoDAO", "PaqueteDAO", "ReservaDAO"]

