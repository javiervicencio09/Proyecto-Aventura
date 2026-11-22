"""
Punto de Entrada Principal del Sistema Viajes Aventura.
Inicia la capa de persistencia y cede el control a la capa de presentación.
"""
import sys
import os

# Asegurar que la raíz del proyecto esté en el PYTHONPATH
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.persistencia.base_datos import inicializar_base_datos, poblar_datos_semilla
from src.persistencia.conexion import ConexionError, obtener_motor
from src.presentacion.menu_principal import iniciar_aplicacion


def main():
    print("Iniciando Sistema Viajes Aventura...")

    try:
        # 1. Capa de Persistencia: Inicialización de esquema y datos semilla
        print(f" -> Verificando base de datos (Motor: '{obtener_motor()}')...")
        inicializar_base_datos()
        poblar_datos_semilla()
        print(" -> Base de datos inicializada correctamente.")
    except ConexionError as e:
        print(f"\n[ERROR CRITICO DE PERSISTENCIA] No se pudo conectar a la base de datos:")
        print(f"  {e}")
        print("\nRevise el archivo .env y asegurese de que la configuracion sea correcta.")
        sys.exit(1)
    except Exception as e:
        print(f"\n[ERROR INESPERADO AL INICIAR]: {e}")
        sys.exit(1)

    # 2. Capa de Presentación: Ejecución de la interfaz de usuario
    try:
        iniciar_aplicacion()
    except KeyboardInterrupt:
        print("\n\nAplicacion finalizada por el usuario.")
        sys.exit(0)


if __name__ == "__main__":
    main()

