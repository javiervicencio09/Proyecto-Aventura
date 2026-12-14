# Laboratorio de Pruebas, Correcciones y Auditoría Crítica con IA — Viajes Aventura

Este documento registra las evidencias de calidad del **Sprint 3** (Láminas 10, 11 y 12): ejecución de casos válidos e inválidos, reproducción y corrección de fallos reales, verificación de persistencia en ambos motores (**SQLite** y **MySQL**) y auditoría crítica de una regla de código con Inteligencia Artificial.

---

## 1. Suite Automatizada de Pruebas por Capas (`tests/test_layers.py`)

Comando reproducible desde la raíz del proyecto:
```bash
python -m unittest tests/test_layers.py -v
```

| Test Automatizado | Capa / Hito Comprobado | Resultado |
| :--- | :--- | :---: |
| `test_01_persistence_connection_and_v2_tables` | Apertura/cierre de conexión y existencia de las 8 tablas del Modelo Físico v2. | `OK` |
| `test_02_security_pbkdf2_and_strict_two_roles` | Hashing `PBKDF2-HMAC-SHA256` con sal aleatoria única y rechazo estricto de cualquier rol distinto de `'admin'` y `'client'`. | `OK` |
| `test_03_domain_entities_validation_and_methods` | Invariantes POO (`Destination.retire`, `TravelPackage.validate_itinerary`, `PackageDeparture.deduct_slots`). | `OK` |
| `test_04_service_layer_enforces_role_permissions` | Control RBAC en servicios: bloqueo con `PermissionDeniedError` ante usuarios no autenticados o clientes intentando acciones de Admin. | `OK` |
| `test_05_milestone1_destinations_crud_and_history_protection` | CRUD completo de Destinos, persistencia tras reinicio, retiro lógico y bloqueo de borrado físico si participa en paquetes. | `OK` |
| `test_06_milestone2_package_rules_and_multiple_departures` | Rechazo de paquetes con < 2 destinos o destinos duplicados, cálculo automático de precios y múltiples salidas independientes. | `OK` |
| `test_07_milestone3_three_slots_mini_challenge_and_privacy` | Mini desafío de salida con 3 cupos (Ana 2 → OK, Pedro 2 → Rechazado, Sofía 1 → OK y cierre) + privacidad entre clientes. | `OK` |
| `test_08_historical_snapshot_and_full_stage_tracking_flow` | Inmutabilidad de `unit_price_snapshot` e `itinerary_snapshot`, sincronización de etapas/pasajeros y reporte filtrado por paquete, período y estado. | `OK` |
| `test_09_presentation_controller_and_numeric_parser` | Desacoplamiento de Presentación respecto a Persistencia y parseo numérico seguro de decimales y miles. | `OK` |

---

## 2. Registro del Laboratorio de Pruebas y Correcciones (Sprint 3 — Lámina 10)

| # | Caso ejecutado | Entrada / Acción | Resultado esperado | Resultado observado inicialmente (Fallo) | Corrección aplicada y nueva comprobación |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **1** | **Ingreso de monto con punto decimal en consola** | Ingresar costo base `150000.50` en creación/edición de destino. | Guardar `150000.5` CLP sin alterar la magnitud del monto. | La función anterior hacía `.replace(".", "")` indiscriminadamente, transformando `150000.50` en `15000050.0` (100 veces mayor). | Se implementó `parse_numeric_amount()` en [`src/presentation/console_ui.py`](../src/presentation/console_ui.py) diferenciando separadores de miles (`$150.000`, `1.250.000`) de decimales (`150000.50`, `150000,50`). Comprobado en `test_09`. |
| **2** | **Atomicidad al reservar con datos inválidos de pasajero** | Solicitar reserva para 2 pasajeros donde el segundo pasajero tiene documento inválido o duplicado. | Rechazar toda la operación dejando intactos los cupos disponibles de la salida. | En la versión previa, el servicio descontaba el cupo en una conexión con `commit` antes de insertar la reserva; si fallaba el registro posterior, el cupo se perdía. | Se validan todos los `Passenger` antes de abrir transacción y se unificó el descuento condicional de cupos + inserción de reserva, pasajeros y etapas en una sola transacción dentro de `ReservationDAO.create_atomic_reservation()`. |
| **3** | **Visualización de correo del titular en panel Admin** | Abrir listado administrativo de todas las reservas del sistema. | Mostrar el correo electrónico real (`r.user_email`) en la columna `Correo`. | La fila de la tabla imprimía `r.status` por error en la columna correspondiente al correo del cliente. | Se corrigió el mapeo en `_admin_reservations_and_progress_menu` dentro de [`src/presentation/main_menu.py`](../src/presentation/main_menu.py) mostrando `r.user_email`. |
| **4** | **Intento de acceso cruzado entre clientes en servicios** | El cliente `Pedro` invoca `cancel_reservation` o `get_reservation_detail` sobre el ID de reserva de `Ana`. | Bloquear la acción en la capa de Servicios con `PermissionDeniedError`, incluso fuera de la consola. | La verificación de pertenencia estaba únicamente en la interfaz de consola, permitiendo cancelar reservas ajenas si se invocaba el servicio directamente. | Se incorporó `require_owner_or_admin(actor, row["user_id"])` en `ReservationService` y `TripProgressService`. Comprobado en `test_04` y `test_07`. |

---

## 3. Revisión Crítica de una Regla de Código con IA (Sprint 3 — Lámina 11)

| Aspecto | Registro de Auditoría del Equipo |
| :--- | :--- |
| **Regla evaluada** | *"En una reserva multipasajero, cada pasajero debe quedar identificado individualmente y su progreso por etapas debe sincronizar el estado general del pasajero y de la reserva"* (`RF-11`, `RF-13`). |
| **Fragmento revisado** | Métodos `ReservationService.create_reservation()` y `TripProgressDAO.update_stage_and_sync()`. |
| **Caso límite propuesto por la IA** | 1. *"¿Qué ocurre si un mismo cliente ingresa dos pasajeros con exactamente el mismo RUT/pasaporte (`document_id`) dentro de la misma reserva?"* <br>2. *"¿Qué ocurre si el Administrador intenta actualizar una etapa (`trip_progress`) perteneciente a una reserva que el cliente acaba de cancelar (`status = 'cancelled'`)?"* |
| **Ejecución con datos ficticios** | Se probó enviar `[{"full_name": "Ana Martínez", "document_id": "18.111.222-3"}, {"full_name": "Ana Clon", "document_id": "18.111.222-3"}]` en una salida abierta, y actualizar `stage_status = 'completed'` sobre una reserva previamente cancelada. |
| **Contraste con requerimientos y decisión** | **Aceptada e implementada.** <br>1. En `ReservationService.create_reservation()` se añadió control de unicidad de `document_id` normalizado dentro de la reserva antes de persistir (`RF-14`). <br>2. En `TripProgressDAO.update_stage_and_sync()` se verifica `if curr_dict["reservation_status"] == "cancelled": raise ValueError(...)`, impidiendo reactivar accidentalmente reservas canceladas (`RF-13`). |

---

## 4. Comprobación en Ambos Motores (SQLite y MySQL) y Persistencia al Reiniciar

1. **En SQLite (`DB_ENGINE=sqlite`):**
   - Ejecutado y verificado mediante `python -m unittest tests/test_layers.py -v` (`9/9 OK`) y ejecución de `python main.py` creando `viajes_aventura.db`. Al cerrar el proceso y reabrir una nueva instancia de los servicios, destinos, paquetes, salidas, reservas y avances permanecen íntegros.
2. **En MySQL (`DB_ENGINE=mysql`):**
   - Con el servicio MySQL activo (ej. XAMPP en `localhost:3306`), basta crear o inicializar el esquema con [`docs/sql/schema_mysql.sql`](./sql/schema_mysql.sql), configurar `DB_ENGINE=mysql` y `DB_NAME=viajes_aventura` en `.env`, y ejecutar exactamente los mismos dos comandos (`python -m unittest tests/test_layers.py -v` y `python main.py`). `connection.py` conmuta automáticamente el conector a `PyMySQL` (`DictCursor`) y los marcadores parametrizados de `?` a `%s` sin cambiar una sola línea de las capas superiores.
