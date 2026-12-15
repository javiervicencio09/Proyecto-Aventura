import getpass
import os
import re
from typing import Any, List, Optional

def clear_screen() -> None:
    os.system("cls" if os.name == "nt" else "clear")

def print_banner() -> None:
    print("=" * 78)
    print("        *** VIAJES AVENTURA - SISTEMA INTEGRADO DE GESTIÓN TURÍSTICA ***")
    print("      Arquitectura por Capas: Presentación | Servicios | Dominio | BD")
    print("=" * 78)

def print_header(title: str) -> None:
    print("\n" + "-" * 78)
    print(f"  >> {title.upper()}")
    print("-" * 78)

def pause() -> None:
    input("\nPresione [ENTER] para continuar...")

def parse_numeric_amount(raw: str) -> float:
    """
    Safely parses monetary or decimal strings entered by Spanish/Chilean or standard users:
    - '$150.000' or '1.250.000' -> 150000.0 / 1250000.0 (thousands separator)
    - '150.000,50' -> 150000.50
    - '150000,50' -> 150000.50
    - '150000.50' or '120.5' -> 150000.50 / 120.5 (preserves decimal point!)
    """
    cleaned = raw.strip().replace("$", "").replace(" ", "")
    if not cleaned:
        raise ValueError("Empty numeric value")

    if "." in cleaned and "," in cleaned:
        cleaned = cleaned.replace(".", "").replace(",", ".")
    elif "," in cleaned:
        cleaned = cleaned.replace(",", ".")
    elif cleaned.count(".") > 1:
        cleaned = cleaned.replace(".", "")
    elif re.match(r"^-?\d{1,3}\.\d{3}$", cleaned):
        cleaned = cleaned.replace(".", "")

    return float(cleaned)

def prompt_text(label: str, required: bool = True) -> str:
    while True:
        value = input(f"{label}: ").strip()
        if not value and required:
            print("  [!] Este campo es obligatorio y no puede quedar vacío.")
            continue
        return value

def prompt_text_default(label: str, current_value: str) -> str:
    shown = current_value if current_value else "vacío"
    value = input(f"{label} [{shown}]: ").strip()
    return value if value else current_value

def prompt_password(label: str = "Contraseña") -> str:
    try:
        return getpass.getpass(f"{label}: ").strip()
    except Exception:
        return input(f"{label} (visible): ").strip()

def prompt_int(label: str, min_val: int = 0) -> int:
    while True:
        raw = input(f"{label}: ").strip()
        try:
            value = int(raw)
            if value < min_val:
                print(f"  [!] Ingrese un número entero mayor o igual a {min_val}.")
                continue
            return value
        except ValueError:
            print("  [!] Entrada inválida. Ingrese un número entero válido.")

def prompt_optional_int(label: str, min_val: int = 1) -> Optional[int]:
    while True:
        raw = input(f"{label}: ").strip()
        if not raw:
            return None
        try:
            value = int(raw)
            if value < min_val:
                print(f"  [!] El número debe ser mayor o igual a {min_val}.")
                continue
            return value
        except ValueError:
            print("  [!] Entrada inválida. Ingrese un número entero o presione ENTER.")

def prompt_float(label: str, min_val: float = 0.0) -> float:
    while True:
        raw = input(f"{label}: ").strip()
        try:
            value = parse_numeric_amount(raw)
            if value < min_val:
                print(f"  [!] El monto debe ser mayor o igual a {min_val:,.0f}.")
                continue
            return value
        except ValueError:
            print("  [!] Entrada inválida. Ingrese un monto numérico válido.")

def prompt_float_default(label: str, current_value: float, min_val: float = 0.0) -> float:
    while True:
        raw = input(f"{label} [{current_value:,.0f}]: ").strip()
        if not raw:
            return current_value
        try:
            value = parse_numeric_amount(raw)
            if value < min_val:
                print(f"  [!] El monto debe ser mayor o igual a {min_val:,.0f}.")
                continue
            return value
        except ValueError:
            print("  [!] Entrada inválida. Ingrese un monto numérico válido.")

def truncate_text(text: str, max_len: int = 34) -> str:
    cleaned = (text or "").strip()
    if not cleaned:
        return "-"
    if len(cleaned) <= max_len:
        return cleaned
    return cleaned[: max_len - 3] + "..."

def print_table(columns: List[str], rows: List[List[Any]]) -> None:
    if not rows:
        print("\n  (No se encontraron registros para mostrar)")
        return

    widths = [len(col) for col in columns]
    for row in rows:
        for idx, cell in enumerate(row):
            widths[idx] = max(widths[idx], len(str(cell)))

    separator = "+" + "+".join("-" * (w + 2) for w in widths) + "+"
    header_line = "|" + "|".join(f" {columns[i].center(widths[i])} " for i in range(len(columns))) + "|"

    print(separator)
    print(header_line)
    print(separator)
    for row in rows:
        data_line = "|" + "|".join(f" {str(row[i]).ljust(widths[i])} " for i in range(len(row))) + "|"
        print(data_line)
    print(separator)
