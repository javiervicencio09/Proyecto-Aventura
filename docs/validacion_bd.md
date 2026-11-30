# Validación del Modelo Físico de Base de Datos (v2) — Viajes Aventura

Este documento respalda la **Tarjeta 1 del Sprint 2** (`Finalizar y validar la base de datos`). Presenta la evolución al **Modelo Físico v2**, su esquema relacional completo, las respuestas justificadas a las **10 preguntas de validación** con datos ficticios comprobados y el **registro de auditoría de diseño con IA**.

---

## 1. Evolución del Modelo Físico (v1 -> v2)

El modelo v1 inicial cubría las 5 entidades básicas (`users`, `destinations`, `packages`, `package_destinations`, `reservations`). Al contrastarlo con los **3 hitos funcionales** de la Semana 2, se incorporaron mejoras estructurales clave en el **Modelo Físico v2** (disponible en [`docs/sql/schema_sqlite.sql`](./sql/schema_sqlite.sql), [`docs/sql/schema_mysql.sql`](./sql/schema_mysql.sql) y [`docs/modelo_fisico_v2.drawio`](./modelo_fisico_v2.drawio)):

| Mejora en v2 | Hito asociado | Problema que resuelve |
| :--- | :--- | :--- |
| `destinations.name` `UNIQUE` + `is_active` + `ON DELETE RESTRICT` | Hito 1 (Destinos) | Evita duplicados y permite retirar un destino (`is_active = 0`) sin perder el historial de paquetes ni reservas pasadas. |
| `package_destinations.visit_order` | Hito 2 (Paquetes) | Define explícitamente el **orden de visita** de cada parada en el itinerario del paquete. |
| Nueva tabla `package_departures` | Hito 2 (Paquetes) | Separa la definición del paquete de sus **salidas programadas por fecha**, permitiendo precios y cupos independientes por fecha. |
| `reservations.passenger_count`, `unit_price_snapshot`, `itinerary_snapshot`, `responsible_user_id` | Hito 2 y 3 | Congela el precio e itinerario contratado en reservas pasadas e identifica al responsable asignado. |
| Nueva tabla `reservation_passengers` | Hito 3 (Reservas) | Permite registrar **uno o varios pasajeros** por reserva y consultar su estado (`pendiente`, `viajando`, `finalizado`, `cancelado`). |
| Nueva tabla `trip_progress` | Hito 3 (Seguimiento) | Registra el avance de cada pasajero por **etapa del itinerario**, guardando fecha de actualización, notas y responsable. |

### Diagrama Entidad-Relación (Modelo v2)

```mermaid
erDiagram
    users ||--o{ reservations : "realiza / es responsable"
    users ||--o{ trip_progress : "actualiza etapa"
    destinations ||--o{ package_destinations : "se usa en"
    packages ||--|{ package_destinations : "incluye en orden"
    packages ||--o{ package_departures : "tiene salidas"
    package_departures ||--o{ reservations : "recibe"
    reservations ||--|{ reservation_passengers : "registra"
    reservations ||--o{ trip_progress : "controla"
    reservation_passengers ||--o{ trip_progress : "cursa"
    package_destinations ||--o{ trip_progress : "corresponde a etapa"
```

---

## 2. Datos Ficticios de Comprobación

Todos los ejemplos y consultas de este documento fueron ejecutados sobre SQLite utilizando [`docs/sql/datos_ejemplo_v2.sql`](./sql/datos_ejemplo_v2.sql):
- **Destinos:** `1. Santiago` (activo), `2. Mendoza` (retirado `is_active = 0`), `3. Buenos Aires` (activo).
- **Paquetes:**
  - `Paquete 1`: *"Travesía Andina y Río de la Plata"* (Orden: `1. Santiago -> 2. Mendoza -> 3. Buenos Aires`).
  - `Paquete 2`: *"Escapada Binacional Express"* (Orden: `1. Santiago -> 2. Buenos Aires`).
- **Salidas de Paquete 1:**
  - `Salida 1`: `2026-12-05` al `2026-12-12`, `$550.000`, `3` cupos totales (`0` disponibles, cerrada).
  - `Salida 2`: `2027-01-15` al `2027-01-22`, `$590.000`, `10` cupos totales (`8` disponibles, abierta).

---

## 3. Respuestas a las 10 Preguntas de Validación

### Parte A · Oferta y Reservas

#### 1. ¿Qué paquetes usan un destino que deja de ofrecerse?
- **Diseño:** Al retirar un destino se cambia `destinations.is_active = 0` (retiro lógico) y se mantiene la relación `ON DELETE RESTRICT` en `package_destinations.destination_id`. Así nunca se borra la historia y se pueden consultar todos los paquetes que lo utilizaban.
- **SQL de validación:**
  ```sql
  SELECT p.id, p.name AS paquete, d.name AS destino, d.is_active
  FROM packages p
  JOIN package_destinations pd ON p.id = pd.package_id
  JOIN destinations d ON pd.destination_id = d.id
  WHERE d.is_active = 0;
  ```
- **Resultado con datos de ejemplo:** Devuelve `Paquete 1: Travesía Andina y Río de la Plata` usando `Mendoza` (`is_active = 0`).

#### 2. ¿Qué destinos incluye el paquete X y en qué orden se visitan?
- **Diseño:** La tabla asociativa `package_destinations` incluye `visit_order` (`CHECK >= 1` y `UNIQUE (package_id, visit_order)`), lo que garantiza un orden secuencial sin ambigüedades.
- **SQL de validación:**
  ```sql
  SELECT p.name AS paquete, pd.visit_order, d.name AS destino
  FROM package_destinations pd
  JOIN packages p ON pd.package_id = p.id
  JOIN destinations d ON pd.destination_id = d.id
  WHERE p.id = 1
  ORDER BY pd.visit_order ASC;
  ```
- **Resultado con datos de ejemplo:** `1. Santiago` -> `2. Mendoza` -> `3. Buenos Aires`.

#### 3. ¿El mismo paquete tiene cupos independientes para distintas fechas?
- **Diseño:** Sí. `packages` define el circuito y `package_departures` modela cada fecha programada (`start_date`, `end_date`) con sus propios atributos `price`, `total_slots`, `available_slots` y `status`.
- **SQL de validación:**
  ```sql
  SELECT id AS salida_id, start_date, end_date, price, total_slots, available_slots, status
  FROM package_departures
  WHERE package_id = 1;
  ```
- **Resultado con datos de ejemplo:**
  - `Salida 1` (`2026-12-05` al `2026-12-12`): `$550.000`, `0` de `3` cupos disponibles (`cerrada`).
  - `Salida 2` (`2027-01-15` al `2027-01-22`): `$590.000`, `8` de `10` cupos disponibles (`abierta`).

#### 4. ¿Quién realizó la reserva y qué personas viajarán?
- **Diseño:** `reservations.user_id` identifica al cliente titular que contrató la reserva (`users`), mientras que `reservation_passengers` lista a cada persona que viajará (`full_name`, `document_id`, `travel_status`), permitiendo que el titular reserve para sí mismo y/o terceros.
- **SQL de validación:**
  ```sql
  SELECT r.id AS reserva_id, u.full_name AS titular, rp.full_name AS pasajero, rp.document_id
  FROM reservations r
  JOIN users u ON r.user_id = u.id
  JOIN reservation_passengers rp ON r.id = rp.reservation_id
  ORDER BY r.id, rp.id;
  ```
- **Resultado con datos de ejemplo:** En la `Reserva 1`, la titular `Ana Martínez` reservó para 2 pasajeros: `Ana Martínez` (`18.111.222-3`) y `Luis Martínez` (`19.333.444-5`).

#### 5. ¿Cómo calculan los cupos disponibles antes de confirmar?
- **Diseño:** Antes de confirmar una reserva para `N` pasajeros (`passenger_count`), la lógica de negocio valida `departure.status == 'abierta'` y `departure.available_slots >= N`, ejecutando una actualización atómica `UPDATE package_departures SET available_slots = available_slots - N WHERE id = ? AND available_slots >= N` (respaldada por el `CHECK (available_slots >= 0)` en BD).
- **Mini Desafío (Lámina 7 — Salida con 3 cupos):**
  1. **Ana solicita reserva para 2 pasajeros:** `3 >= 2` -> **Confirmada**. Queda `1` cupo disponible.
  2. **Pedro solicita reserva para 2 pasajeros:** `1 < 2` -> **Rechazada** por cupos insuficientes (`Queda 1 cupo`).
  3. **Tercera solicitud (Sofía) para 1 pasajero:** `1 >= 1` -> **Confirmada**. Quedan `0` cupos disponibles y la salida pasa a estado `cerrada`.

---

### Parte B · Avance e Historial

#### 6. ¿Cuántos pasajeros están pendientes, viajando o con viaje finalizado?
- **Diseño:** Cada fila en `reservation_passengers` posee la columna `travel_status` (`pendiente`, `viajando`, `finalizado`, `cancelado`), permitiendo obtener el conteo directo con una consulta de agregación.
- **SQL de validación:**
  ```sql
  SELECT travel_status, COUNT(*) AS cantidad
  FROM reservation_passengers
  GROUP BY travel_status;
  ```
- **Resultado con datos de ejemplo:** `pendiente: 3`, `viajando: 2`, `finalizado: 2`.

#### 7. ¿Qué etapas completó una persona y cuál está cursando?
- **Diseño:** La tabla `trip_progress` vincula cada pasajero (`passenger_id`) con cada parada del paquete (`package_destination_id`) y registra su `stage_status` (`completada`, `en_curso`, `pendiente`).
- **SQL de validación:**
  ```sql
  SELECT rp.full_name, pd.visit_order, d.name AS etapa, tp.stage_status, tp.updated_at
  FROM trip_progress tp
  JOIN reservation_passengers rp ON tp.passenger_id = rp.id
  JOIN package_destinations pd ON tp.package_destination_id = pd.id
  JOIN destinations d ON pd.destination_id = d.id
  WHERE tp.reservation_id = 1 AND rp.id = 1
  ORDER BY pd.visit_order;
  ```
- **Resultado con datos de ejemplo (Ana Martínez en Reserva 1):**
  - Etapa 1 (`Santiago`): `completada` (`2026-12-05 18:00:00`)
  - Etapa 2 (`Mendoza`): `en_curso` (`2026-12-07 10:00:00`)
  - Etapa 3 (`Buenos Aires`): `pendiente`

#### 8. ¿Cada reserva conserva avances, fechas y responsables propios?
- **Diseño:** Sí. `reservations` almacena `reservation_date` y `responsible_user_id` (responsable asignado a la reserva), y cada registro en `trip_progress` guarda `reservation_id`, `updated_at`, `updated_by_user_id` (usuario administrador/operador que registró el avance) y `notes`.

#### 9. ¿Cuántas personas usaron el paquete X durante un período?
- **Diseño:** Sumando `reservations.passenger_count` filtrado por `package_departures.package_id`, rango de fechas (`start_date`) y excluyendo reservas `cancelada`.
- **SQL de validación:**
  ```sql
  SELECT p.name, SUM(r.passenger_count) AS total_personas
  FROM reservations r
  JOIN package_departures dep ON r.departure_id = dep.id
  JOIN packages p ON dep.package_id = p.id
  WHERE p.id = 1
    AND r.status != 'cancelada'
    AND dep.start_date BETWEEN '2026-12-01' AND '2027-01-31'
  GROUP BY p.id;
  ```
- **Resultado con datos de ejemplo:** `5` personas en total (`3` en diciembre 2026 + `2` en enero 2027).

#### 10. ¿Pueden recuperar el precio y el itinerario de una reserva anterior?
- **Diseño:** Sí. Aunque el precio de futuras salidas cambie o un destino se retire después, `reservations` guarda `unit_price_snapshot`, `total_paid` e `itinerary_snapshot` congelados al momento de confirmar la compra.
- **SQL de validación:**
  ```sql
  SELECT r.id, u.full_name, r.unit_price_snapshot, r.total_paid, r.itinerary_snapshot, r.status
  FROM reservations r
  JOIN users u ON r.user_id = u.id
  WHERE r.id = 4;
  ```
- **Resultado con datos de ejemplo (`Reserva 4`):** `Pedro Gómez`, unitario `$340.000`, total pagado `$680.000`, itinerario `'1. Santiago -> 2. Buenos Aires'`, estado `'finalizada'`.

---

## 4. Registro de Revisión del Diseño con IA (Auditoría - Lámina 15)

| Aspecto | Detalle |
| :--- | :--- |
| **Regla / Fragmento revisado** | Preservación de condiciones contratadas e itinerario en reservas pasadas (Hito 2 y Pregunta 10) frente al modelo v1. |
| **Observación / Caso límite propuesto por la IA** | *"¿Qué ocurre si un administrador actualiza el precio de un paquete o modifica/reordena las paradas de `package_destinations` después de que un cliente ya pagó una reserva antigua?"* En el modelo v1, la reserva solo tenía `package_id` y `total_paid`, por lo que al consultar el detalle de la reserva meses después, mostraría las fechas o el itinerario nuevo en lugar de lo realmente contratado. |
| **Prueba realizada con datos ficticios** | Se simuló modificar un paquete retirando el destino `Mendoza` y creando una nueva salida a `$590.000` (enero 2027) tras existir reservas a `$550.000` (diciembre 2026) y `$340.000` (noviembre 2026). |
| **Decisión y justificación** | **Aceptada.** Se creó la tabla `package_departures` para independizar fechas y tarifas, y se incorporaron `unit_price_snapshot` e `itinerary_snapshot` en `reservations` (más `ON DELETE RESTRICT` en `destinations` y `package_departures`), garantizando trazabilidad histórica inmutable. |
