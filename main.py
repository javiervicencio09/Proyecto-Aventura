"""
Main Entry Point for the Viajes Aventura System.
Initializes the Persistence Layer and delegates execution to the Presentation Layer.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.persistence.connection import DatabaseConnectionError, get_engine
from src.persistence.database import initialize_database, seed_initial_data
from src.presentation.main_menu import start_application


def main() -> None:
    print("Iniciando Sistema Viajes Aventura...")

    try:
        print(f" -> Verificando base de datos (Motor configurado: '{get_engine()}')...")
        initialize_database()
        seed_initial_data()
        print(" -> Base de datos inicializada y verificada correctamente.")
    except DatabaseConnectionError as exc:
        print("\n[ERROR CRÍTICO DE PERSISTENCIA] No se pudo conectar a la base de datos:")
        print(f"  {exc}")
        print("\nRevise su archivo local .env y verifique que la configuración sea correcta.")
        sys.exit(1)
    except Exception as exc:
        print(f"\n[ERROR INESPERADO AL INICIAR EL SISTEMA]: {exc}")
        sys.exit(1)

    try:
        start_application()
    except KeyboardInterrupt:
        print("\n\nAplicación finalizada por el usuario.")
        sys.exit(0)


if __name__ == "__main__":
    main()
