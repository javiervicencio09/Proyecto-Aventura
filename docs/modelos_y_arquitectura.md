# Modelos de Diseño Integrado y Arquitectura por Capas — Viajes Aventura

Este documento reúne los modelos gráficos de ingeniería de software que representan los **tres hitos funcionales** de **Viajes Aventura** (BPMN, UML de Casos de Uso, UML de Clases con relaciones justificadas y Arquitectura por Capas), garantizando coherencia 1:1 con el código fuente en `src/` y el Modelo Físico de Base de Datos v2.

---

## 1. Procesos de Negocio (BPMN)

Cada hito funcional está representado mediante un proceso BPMN con piscinas/carriles de responsabilidad (*Administrador*, *Asistente de Viajes*, *Cliente*, *Sistema*), compuertas exclusivas de validación y resultados verificables:

### 1.1. Proceso 1 — Gestión de Destinos (Hito 1)
Representa el alta, modificación y política de retiro lógico de destinos maestros conservando el historial de viajes anteriores.

![BPMN 1 - Gestión de Destinos](./diagrams/01_bpmn_gestion_destinos.svg)

### 1.2. Proceso 2 — Preparación de Paquetes y Salidas Programadas (Hito 2)
Representa la selección de **al menos dos destinos activos** en orden de visita, el cálculo del costo base sugerido y la publicación de salidas con fechas, precios y cupos independientes.

![BPMN 2 - Preparación de Paquetes](./diagrams/02_bpmn_preparacion_paquetes.svg)

### 1.3. Proceso 3 — Reservas Multipasajero y Seguimiento del Viaje (Hito 3)
Representa el recorrido completo entre *Cliente*, *Sistema* y *Administrador*: elección de salida abierta, validación y descuento atómico de `N` cupos, registro de pasajeros, actualización de etapas con fecha/responsable y consulta del historial persistente.

![BPMN 3 - Reservas y Seguimiento](./diagrams/03_bpmn_reservas_y_seguimiento.svg)

### 1.4. Proceso 4 — Gestión de Pasajeros y Seguimiento Secuencial (Asistente de Viajes)
Representa el proceso operativo del rol **Asistente de Viajes (`assistant`)** interactuando con el **Sistema** dentro del pool *Viajes Aventura*, incorporando autenticación RBAC, gestión de pasajeros con control de cupos, avance secuencial estricto por destino (`Pendiente` → `En curso` → `Finalizado`), bitácora de actualizaciones y cierre condicionado del viaje.

![BPMN 4 - Asistente de Viajes](./diagrams/08_bpmn_asistente_viajes.svg)

#### Explicación y justificación del proceso diseñado
1. **Autenticación y control de permisos (`¿Permisos válidos?`):** El Asistente inicia sesión y solicita consultar los paquetes y salidas programadas. El Sistema valida sus credenciales y verifica el rol `assistant` (o `admin`). Si falla, se ejecuta el flujo alternativo de **acceso denegado** y termina el proceso.
2. **Registro y asociación de pasajeros con control de cupos (`¿Cupos disponibles?`):** El Asistente registra un nuevo cliente (o selecciona uno existente), lo asocia a una salida programada y consulta la nómina de pasajeros del viaje. El Sistema verifica `available_slots >= N`; si no hay cupos suficientes, rechaza el registro informando el motivo y permite elegir otra salida. Si existen cupos, crea el cliente/reserva, descuenta atómicamente los cupos y registra al asistente como responsable.
3. **Actualización secuencial del itinerario (`¿Transición válida?`):** Durante la ejecución del viaje, el Asistente actualiza el estado de cada destino (`Pendiente` → `En curso` → `Finalizado`). Antes de persistir, el Sistema valida dos reglas críticas: **(a)** respetar el orden del itinerario (`visit_order`, donde el destino `k` solo puede iniciar si `k-1` ya está `Finalizado`), y **(b)** garantizar que **no exista más de un destino `En curso` simultáneamente** en la misma salida. Ante cualquier incumplimiento, rechaza la transición solicitando corregir la etapa; si es válida, guarda el nuevo estado, sincroniza a los pasajeros y registra el cambio en la bitácora histórica (`fecha/hora`, `responsable`, `estado anterior`, `estado nuevo` y `observaciones`).
4. **Seguimiento general y cierre del viaje (`¿Todos finalizados?`):** El Asistente consulta el seguimiento general y solicita finalizar el viaje. El Sistema comprueba si todos los destinos de la salida se encuentran en estado `Finalizado`. Si queda alguno `Pendiente` o `En curso`, impide el cierre y devuelve al Asistente a continuar el recorrido; cuando la totalidad del itinerario está `Finalizado`, marca la salida y sus reservas como `completed`, registra el cierre en la bitácora y finaliza el proceso.
5. **Ejemplo de ejecución (paquete de 3 destinos):**
   - *Antes de iniciar:* Destino 1 (`Pendiente`), Destino 2 (`Pendiente`), Destino 3 (`Pendiente`).
   - *Inicio:* Destino 1 (`En curso`), Destino 2 (`Pendiente`), Destino 3 (`Pendiente`).
   - *1.er destino completado:* Destino 1 (`Finalizado`), Destino 2 (`En curso`), Destino 3 (`Pendiente`).
   - *2.do destino completado:* Destino 1 (`Finalizado`), Destino 2 (`Finalizado`), Destino 3 (`En curso`).
   - *Término del viaje:* Destino 1 (`Finalizado`), Destino 2 (`Finalizado`), Destino 3 (`Finalizado`) → **Viaje finalizado**.

---

## 2. Diagrama UML de Casos de Uso Integrado

Muestra el límite del sistema **Viajes Aventura** y la separación de funcionalidades entre los dos únicos actores del dominio: **Administrador (`admin`)** y **Cliente (`client`)**.

![UML de Casos de Uso](./diagrams/04_uml_casos_de_uso.svg)

---

## 3. Diagrama UML de Clases y Justificación de Relaciones

Todas las clases, atributos, tipos y operaciones del diagrama coinciden exactamente con las entidades POO implementadas en [`src/domain/`](../src/domain):

![UML de Clases Integrado](./diagrams/05_uml_clases.svg)

### Justificación de Relaciones y Multiplicidades a partir de los Requerimientos

| Relación en UML | Multiplicidad | Tipo | Justificación desde las reglas del negocio |
| :--- | :---: | :---: | :--- |
| `User` ── `Reservation` (*places*) | `1` a `0..*` | Asociación | Un cliente registrado puede tener cero o muchas reservas a lo largo del tiempo, pero toda reserva pertenece a un único cliente titular (`RF-11`, `RNF-02`). |
| `Reservation` ◆── `Passenger` (*includes*) | `1` a `1..*` | Composición | Cada reserva incluye **uno o varios pasajeros** (`RF-11`). Los registros de pasajeros por reserva no existen sin su reserva contenedora. |
| `TravelPackage` ◆── `ItineraryStop` (*composes*) | `1` a `2..*` | Composición | Un paquete turístico debe combinar **al menos dos destinos** en un orden de visita (`RF-05`). Las paradas componen la estructura interna del paquete. |
| `ItineraryStop` ── `Destination` (*visits*) | `0..*` a `1` | Asociación | Cada parada apunta a un destino maestro, y un mismo destino puede reutilizarse en múltiples paquetes (`RF-01`, `RF-03`). Si el destino se retira, los paquetes históricos conservan su referencia. |
| `TravelPackage` ── `PackageDeparture` (*schedules*) | `1` a `0..*` | Asociación | Un mismo paquete puede programarse en distintas fechas con precios y cupos propios (`RF-06`). |
| `Reservation` ── `PackageDeparture` (*books*) | `0..*` a `1` | Asociación | Cada reserva descuenta cupos sobre una **salida programada concreta**, diferenciando reservas del mismo paquete en fechas distintas (`RF-06`, `RF-11`). |
| `Passenger` ── `TripProgress` (*tracks*) | `1` a `0..*` | Asociación | Permite conocer qué etapas completó cada persona individualmente y cuál está cursando (`RF-13`). |
| `TripProgress` ── `ItineraryStop` (*stage of*) | `0..*` a `1` | Asociación | Vincula cada registro de avance con la etapa ordenada del recorrido correspondiente (`RF-13`). |

---

## 4. Arquitectura por Capas y Trazabilidad de Reglas

![Arquitectura por Capas](./diagrams/06_arquitectura_por_capas.svg)

### ¿Cómo aparece una misma regla en BPMN, UML, BD y Código por Capas? *(Síntesis para Defensa)*

1. **Regla A — Mínimo 2 destinos activos ordenados y retiro sin perder historial:**
   - **BPMN 2:** Compuerta exclusiva `¿Itinerario válido?` exige ≥ 2 destinos activos sin repetir.
   - **UML de Clases:** Multiplicidad de composición `1 ◆── 2..*` entre `TravelPackage` e `ItineraryStop`, método `TravelPackage.validate_itinerary()` y método `Destination.retire()`.
   - **Base de Datos v2:** `destinations.is_active`, `FOREIGN KEY (destination_id) ON DELETE RESTRICT`, `UNIQUE (package_id, visit_order)` y `UNIQUE (package_id, destination_id)`.
   - **Código por Capas:** `TravelPackage.validate_itinerary()` en Dominio, `PackageService.create_package()` y `DestinationService.delete_destination()` en Servicios, y `PackageDAO` / `DestinationDAO` en Persistencia.

2. **Regla B — Control atómico de cupos por salida en reservas multipasajero:**
   - **BPMN 3:** Compuerta `¿Cupos suficientes?` (`available_slots >= N`) antes de confirmar y descontar.
   - **UML de Clases:** `PackageDeparture.has_availability(requested_slots)` y `deduct_slots(quantity)`, más composición `Reservation 1 ◆── 1..* Passenger`.
   - **Base de Datos v2:** `CHECK (available_slots >= 0 AND available_slots <= total_slots)` en `package_departures` y `CHECK (passenger_count >= 1)` en `reservations`.
   - **Código por Capas:** `ReservationService.create_reservation()` valida sesión y pasajeros, y `ReservationDAO.create_atomic_reservation()` ejecuta el `UPDATE` condicional de cupos y los `INSERT` de reserva, pasajeros y etapas dentro de una única transacción SQL.
