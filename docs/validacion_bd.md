# Validación del Modelo Físico de Base de Datos (v2) — Viajes Aventura

Este documento respalda el diseño y comprobación de la base de datos integrada del sistema **Viajes Aventura** (Sprints 2 y 3). Presenta la evolución desde el borrador v1 al **Modelo Físico v2** en inglés (compatible con **SQLite** y **MySQL**), las respuestas demostradas a las **10 preguntas de validación**, la resolución del **Mini Desafío de 3 cupos** y la **auditoría de diseño con IA**.

---

## 1. Evolución del Modelo Físico (`v1` → `v2`)

El borrador preliminar v1 ([`docs/plantilla BDD.jpg`](./plantilla%20BDD.jpg)) contemplaba 5 tablas iniciales con nombres de entidad en español y asociaba las reservas directamente a `packages`. Para cumplir la convención obligatoria (*SQL y Python en inglés*) y resolver los **3 hitos funcionales**, el **Modelo Físico v2** evoluciona a **8 tablas relacionales** implementadas en [`docs/sql/schema_sqlite.sql`](./sql/schema_sqlite.sql), [`docs/sql/schema_mysql.sql`](./sql/schema_mysql.sql) y [`src/persistence/database.py`](../src/persistence/database.py):

| Mejora estructural en Modelo v2 | Hito | Regla de negocio que garantiza |
| :--- | :---: | :--- |
| `users.role` restringido a `('admin', 'client')` | Transversal | Alinea los permisos estrictamente a los dos actores del sistema (**Administrador** y **Cliente**). |
| `destinations` con `name UNIQUE`, `country`, `is_active` y `ON DELETE RESTRICT` | Hito 1 | Impide duplicados y permite retirar un destino (`is_active = 0`) sin perder viajes ni paquetes históricos. |
| `package_destinations` con `visit_order` + `UNIQUE(package_id, visit_order)` y `UNIQUE(package_id, destination_id)` | Hito 2 | Garantiza un orden de visita secuencial sin destinos repetidos dentro del mismo paquete. |
| Nueva tabla `package_departures` (`start_date`, `end_date`, `price`, `total_slots`, `available_slots`, `status`) | Hito 2 | Permite ofrecer el mismo paquete en múltiples fechas con precios y capacidades independientes. |
| `reservations` con `passenger_count`, `unit_price_snapshot`, `total_paid`, `itinerary_snapshot`, `responsible_user_id` | Hitos 2 y 3 | Congela de forma inmutable las condiciones contratadas al reservar aunque la oferta futura cambie. |
| Nueva tabla `reservation_passengers` (`full_name`, `document_id`, `travel_status`) | Hito 3 | Registra `1..N` pasajeros por reserva y permite consultar cuántos están `pending`, `traveling` o `completed`. |
| Nueva tabla `trip_progress` (`stage_status`, `updated_at`, `updated_by_user_id`, `notes`) | Hito 3 | Registra el avance por etapa de cada pasajero conservando fecha/hora y administrador responsable. |

### Diagrama Físico v2

![Modelo Físico de Base de Datos v2](./diagrams/07_modelo_fisico_v2.svg)

*(Archivo editable disponible en [`docs/diagrams/07_modelo_fisico_v2.drawio`](./diagrams/07_modelo_fisico_v2.drawio)).*

---

## 2. Datos Ficticios de Comprobación

Todas las consultas siguientes se comprueban de forma repetible ejecutando [`docs/sql/schema_sqlite.sql`](./sql/schema_sqlite.sql) (o [`docs/sql/schema_mysql.sql`](./sql/schema_mysql.sql)) seguido de [`docs/sql/sample_data_v2.sql`](./sql/sample_data_v2.sql), el cual incluye hashes `PBKDF2-HMAC-SHA256` reales verificables:
- **Destinos:** `1. Santiago (Chile)` (`is_active = 1`), `2. Mendoza (Argentina)` (retirado `is_active = 0`), `3. Buenos Aires (Argentina)` (`is_active = 1`).
- **Paquetes:**
  - `Paquete 1`: *"Travesía Andina y Río de la Plata"* (`1. Santiago -> 2. Mendoza -> 3. Buenos Aires`).
  - `Paquete 2`: *"Escapada Binacional Express"* (`1. Santiago -> 2. Buenos Aires`).
- **Salidas del Paquete 1:**
  - `Salida 1`: `2026-12-05` al `2026-12-12`, `$550.000`, `3` cupos totales (`0` disponibles, `status = 'closed'`).
  - `Salida 2`: `2027-01-15` al `2027-01-22`, `$590.000`, `10` cupos totales (`8` disponibles, `status = 'open'`).

---

## 3. Respuestas Justificadas a las 10 Preguntas de Validación

### Parte A · Oferta y Reservas

#### 1. ¿Qué paquetes usan un destino que deja de ofrecerse?
- **Justificación:** Al retirar un destino se actualiza `destinations.is_active = 0` y `package_destinations.destination_id` mantiene `ON DELETE RESTRICT`. Así se conserva intacto el vínculo histórico.
- **SQL:**
  ```sql
  SELECT p.id, p.name AS package_name, d.name AS retired_destination, d.country
  FROM packages p
  INNER JOIN package_destinations pd ON p.id = pd.package_id
  INNER JOIN destinations d ON pd.destination_id = d.id
  WHERE d.is_active = 0;
  ```
- **Resultado comprobado:** `1 | Travesía Andina y Río de la Plata | Mendoza | Argentina`.

#### 2. ¿Qué destinos incluye el paquete X y en qué orden se visitan?
- **Justificación:** `package_destinations.visit_order` almacena la posición exacta `1..N` con restricción `UNIQUE (package_id, visit_order)`.
- **SQL:**
  ```sql
  SELECT p.name AS package_name, pd.visit_order, d.name AS destination, d.country
  FROM package_destinations pd
  INNER JOIN packages p ON pd.package_id = p.id
  INNER JOIN destinations d ON pd.destination_id = d.id
  WHERE p.id = 1
  ORDER BY pd.visit_order ASC;
  ```
- **Resultado comprobado:** `1. Santiago (Chile)` → `2. Mendoza (Argentina)` → `3. Buenos Aires (Argentina)`.

#### 3. ¿El mismo paquete tiene cupos independientes para distintas fechas?
- **Justificación:** Sí. `packages` define el recorrido maestro y `package_departures` modela cada fecha de salida con sus propios campos `price`, `total_slots`, `available_slots` y `status`.
- **SQL:**
  ```sql
  SELECT id AS departure_id, start_date, end_date, price, total_slots, available_slots, status
  FROM package_departures
  WHERE package_id = 1
  ORDER BY start_date ASC;
  ```
- **Resultado comprobado:**
  - `Salida 1` (`2026-12-05` a `2026-12-12`): `$550.000`, `0/3` cupos (`closed`).
  - `Salida 2` (`2027-01-15` a `2027-01-22`): `$590.000`, `8/10` cupos (`open`).

#### 4. ¿Quién realizó la reserva y qué personas viajarán?
- **Justificación:** `reservations.user_id` apunta al cliente titular en `users`, mientras `reservation_passengers` almacena los datos e identificación de cada viajero asociado.
- **SQL:**
  ```sql
  SELECT r.id AS reservation_id, u.full_name AS buyer, rp.full_name AS passenger, rp.document_id
  FROM reservations r
  INNER JOIN users u ON r.user_id = u.id
  INNER JOIN reservation_passengers rp ON r.id = rp.reservation_id
  WHERE r.id = 1;
  ```
- **Resultado comprobado:** Titular `Ana Martínez` reservó para `Ana Martínez` (`18.111.222-3`) y `Luis Martínez` (`19.333.444-5`).

#### 5. ¿Cómo calculan los cupos disponibles antes de confirmar? (Mini Desafío · Salida con 3 cupos)
- **Justificación:** `ReservationDAO.create_atomic_reservation` comprueba `status = 'open'` y `available_slots >= N`, ejecutando en la misma transacción `UPDATE package_departures SET available_slots = available_slots - N ... WHERE id = ? AND status = 'open' AND available_slots >= N` (respaldado por `CHECK (available_slots >= 0 AND available_slots <= total_slots)`).
- **Respuesta del sistema paso a paso (comprobada en `test_07_milestone3_three_slots_mini_challenge_and_privacy`):**
  1. **Ana solicita reserva para 2 pasajeros:** `3 >= 2` → **Confirmada**. Queda `1` cupo disponible (`status = 'open'`).
  2. **Pedro solicita reserva para 2 pasajeros:** `1 < 2` → **Rechazada** con mensaje claro (*"solicitó 2 cupo(s) y solo quedan 1 disponible(s)"*). Sigue quedando `1` cupo.
  3. **Sofía solicita reserva para 1 pasajero:** `1 >= 1` → **Confirmada**. Quedan `0` cupos disponibles y la salida pasa automáticamente a `status = 'closed'`.

---

### Parte B · Avance e Historial

#### 6. ¿Cuántos pasajeros están pendientes, viajando o con viaje finalizado?
- **Justificación:** La columna `reservation_passengers.travel_status` se sincroniza automáticamente al registrar etapas (`pending`, `traveling`, `completed`, `cancelled`).
- **SQL:**
  ```sql
  SELECT travel_status, COUNT(*) AS total_passengers
  FROM reservation_passengers
  GROUP BY travel_status;
  ```
- **Resultado comprobado:** `pending: 3`, `traveling: 2`, `completed: 2`.

#### 7. ¿Qué etapas completó una persona y cuál está cursando?
- **Justificación:** `trip_progress` cruza cada pasajero (`passenger_id`) con cada parada (`package_destination_id`) ordenadas por `visit_order`.
- **SQL:**
  ```sql
  SELECT rp.full_name, pd.visit_order, d.name AS stage, tp.stage_status, tp.updated_at
  FROM trip_progress tp
  INNER JOIN reservation_passengers rp ON tp.passenger_id = rp.id
  INNER JOIN package_destinations pd ON tp.package_destination_id = pd.id
  INNER JOIN destinations d ON pd.destination_id = d.id
  WHERE tp.passenger_id = 1
  ORDER BY pd.visit_order ASC;
  ```
- **Resultado comprobado (Ana Martínez, Reserva 1):** `1. Santiago` (`completed`), `2. Mendoza` (`in_progress`), `3. Buenos Aires` (`pending`).

#### 8. ¿Cada reserva conserva avances, fechas y responsables propios?
- **Justificación:** Sí. `reservations` guarda `reservation_date` y `responsible_user_id`, mientras cada fila en `trip_progress` vincula `reservation_id`, `updated_at`, `updated_by_user_id` (administrador autenticado que ejecutó el cambio) y `notes`.

#### 9. ¿Cuántas personas usaron el paquete X durante un período?
- **Justificación:** Se suma `reservations.passenger_count` (o se cuentan filas en `reservation_passengers`) filtrando `package_departures.package_id`, rango `start_date` y `r.status != 'cancelled'`.
- **SQL:**
  ```sql
  SELECT p.name, SUM(r.passenger_count) AS total_travelers
  FROM reservations r
  INNER JOIN package_departures dep ON r.departure_id = dep.id
  INNER JOIN packages p ON dep.package_id = p.id
  WHERE p.id = 1
    AND r.status != 'cancelled'
    AND dep.start_date BETWEEN '2026-12-01' AND '2027-01-31'
  GROUP BY p.id;
  ```
- **Resultado comprobado:** `5` pasajeros (`3` en la salida de diciembre 2026 + `2` en la salida de enero 2027).

#### 10. ¿Pueden recuperar el precio y el itinerario de una reserva anterior?
- **Justificación:** Sí. `reservations` conserva `unit_price_snapshot`, `total_paid` e `itinerary_snapshot` capturados en el instante exacto de confirmar la compra.
- **SQL:**
  ```sql
  SELECT r.id, u.full_name, r.unit_price_snapshot, r.total_paid, r.itinerary_snapshot, r.status
  FROM reservations r
  INNER JOIN users u ON r.user_id = u.id
  WHERE r.id = 4;
  ```
- **Resultado comprobado:** `Pedro Gómez` | Unitario `$340.000` | Total `$680.000` | Itinerario `'1. Santiago (Chile) -> 2. Buenos Aires (Argentina)'` | Estado `'completed'`.

---

## 4. Auditoría del Diseño de Base de Datos con IA (Sprint 2 — Clase 3, Lámina 15)

| Aspecto | Registro de Auditoría del Equipo |
| :--- | :--- |
| **Regla y fragmento revisado** | Conservación de condiciones contratadas e itinerario en reservas anteriores frente a cambios futuros en destinos o tarifas (Hito 2 y Pregunta 10). |
| **Situación límite propuesta por la IA** | *"Si `reservations` solo referencia `package_id` y el administrador modifica más adelante el precio base, retira un destino o cambia el orden de paradas, cualquier consulta histórica reconstruirá el itinerario nuevo y perderá las condiciones reales contratadas por el cliente."* |
| **Comprobación con datos ficticios** | Se probó en `test_08_historical_snapshot_and_full_stage_tracking_flow` confirmar una reserva a `$240.000`, luego subir el costo de un destino a `$300.000` y retirar el segundo destino. |
| **Decisión y justificación** | **Aceptada.** Se separó `package_departures` para independizar fechas/precios y se agregaron `unit_price_snapshot` e `itinerary_snapshot` en `reservations`, comprobando que la reserva histórica mantiene intactos su precio e itinerario originales tras reiniciar. |
