"""
Utilidades de Consola y Formato Visual.
Capa de Presentación.
"""
import getpass
import os
from typing import List, Dict, Any


def limpiar_pantalla() -> None:
    """Limpia la terminal según el sistema operativo."""
    os.system("cls" if os.name == "nt" else "clear")


def banner() -> None:
    """Imprime el banner principal de la aplicación."""
    print("=" * 65)
    print("   *** VIAJES AVENTURA - SISTEMA DE GESTION TURISTICA ***   ")
    print("      Arquitectura por Capas: Presentacion | Negocio | BD   ")
    print("=" * 65)


def encabezado(titulo: str) -> None:
    """Imprime un subtítulo formateado."""
    print("\n" + "-" * 65)
    print(f"  >> {titulo.upper()}")
    print("-" * 65)


def pausar() -> None:
    """Espera que el usuario presione ENTER para continuar."""
    input("\nPresione [ENTER] para continuar...")


def pedir_texto(etiqueta: str, requerido: bool = True) -> str:
    """Solicita un texto por consola con reintentos si es obligatorio."""
    while True:
        valor = input(f"{etiqueta}: ").strip()
        if not valor and requerido:
            print("  [!] Este campo no puede estar vacío.")
            continue
        return valor


def pedir_password(etiqueta: str = "Contraseña") -> str:
    """Solicita contraseña ocultando caracteres si es posible."""
    try:
        valor = getpass.getpass(f"{etiqueta}: ").strip()
    except Exception:
        valor = input(f"{etiqueta} (visible): ").strip()
    return valor


def pedir_entero(etiqueta: str, min_val: int = 0) -> int:
    """Solicita un número entero válido."""
    while True:
        val_str = input(f"{etiqueta}: ").strip()
        try:
            val = int(val_str)
            if val < min_val:
                print(f"  [!] El valor debe ser mayor o igual a {min_val}.")
                continue
            return val
        except ValueError:
            print("  [!] Ingrese un número entero válido.")


def pedir_flotante(etiqueta: str, min_val: float = 0.0) -> float:
    """Solicita un número decimal válido."""
    while True:
        val_str = input(f"{etiqueta}: ").strip().replace("$", "").replace(".", "").replace(",", ".")
        try:
            val = float(val_str)
            if val < min_val:
                print(f"  [!] El valor debe ser mayor o igual a {min_val}.")
                continue
            return val
        except ValueError:
            print("  [!] Ingrese un valor numérico válido.")


def pedir_texto_con_defecto(etiqueta: str, valor_actual: str) -> str:
    """Solicita un texto permitiendo presionar ENTER para conservar el valor actual."""
    valor = input(f"{etiqueta} [{valor_actual}]: ").strip()
    return valor if valor else valor_actual


def pedir_flotante_con_defecto(etiqueta: str, valor_actual: float, min_val: float = 0.0) -> float:
    """Solicita un número decimal permitiendo presionar ENTER para conservar el valor actual."""
    while True:
        raw = input(f"{etiqueta} [{valor_actual:,.0f}]: ").strip()
        if not raw:
            return valor_actual
        val_str = raw.replace("$", "").replace(".", "").replace(",", ".")
        try:
            val = float(val_str)
            if val < min_val:
                print(f"  [!] El valor debe ser mayor o igual a {min_val}.")
                continue
            return val
        except ValueError:
            print("  [!] Ingrese un valor numérico válido.")


def truncar_texto(texto: str, max_len: int = 35) -> str:
    """Acorta un texto largo para mantener la legibilidad en tablas de consola."""
    limpio = (texto or "").strip()
    if len(limpio) <= max_len:
        return limpio or "-"
    return limpio[: max_len - 3] + "..."


def imprimir_tabla(columnas: List[str], filas: List[List[Any]]) -> None:
    """Imprime una tabla formateada en texto plano."""
    if not filas:
        print("\n  (No se encontraron registros)")
        return

    # Calcular anchos
    anchos = [len(c) for c in columnas]
    for fila in filas:
        for i, celda in enumerate(fila):
            anchos[i] = max(anchos[i], len(str(celda)))

    # Línea separadora
    sep = "+" + "+".join(["-" * (w + 2) for w in anchos]) + "+"

    print(sep)
    # Encabezados
    linea_enc = "|" + "|".join([f" {columnas[i].center(anchos[i])} " for i in range(len(columnas))]) + "|"
    print(linea_enc)
    print(sep)

    # Datos
    for fila in filas:
        linea_datos = "|" + "|".join([f" {str(fila[i]).ljust(anchos[i])} " for i in range(len(fila))]) + "|"
        print(linea_datos)
    print(sep)

