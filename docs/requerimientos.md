# Especificación de Requerimientos de Software (ERS) — Viajes Aventura

Este documento consolida la matriz formal de **Requerimientos Funcionales (RF)** y **Requerimientos No Funcionales (RNF)** del sistema **"Viajes Aventura"**, correspondiente a la Unidad 4 (*TI3021 — Programación Orientada a Objeto Seguro*), junto con el registro de **revisión de ambigüedades asistida por IA** (Sprint 1) y la trazabilidad del modelo de datos (`v1` → `v2`).

---

## 1. Actores del Sistema y Responsabilidades

Con la incorporación del nuevo rol operativo solicitado para la gestión en terreno de pasajeros e itinerarios, el sistema contempla **tres roles de usuario** más el actor **Sistema**:

| Actor / Rol | Identificador interno | Responsabilidades principales |
| :--- | :---: | :--- |
| **Administrador** | `admin` | Gestiona el catálogo maestro de destinos, diseña paquetes turísticos con orden de visita, programa salidas por fecha/precio/cupos, supervisa el seguimiento general, puede ejecutar operaciones del Asistente y consulta reportes globales. |
| **Asistente de Viajes** | `assistant` | Se autentica con credenciales propias, consulta paquetes y salidas programadas, registra nuevos clientes y los asocia a salidas con cupos disponibles, consulta pasajeros por viaje, actualiza secuencialmente el estado de cada destino (`Pendiente` → `En curso` → `Finalizado`), consulta el seguimiento general/bitácora y finaliza el viaje cuando todos sus destinos están finalizados. |
| **Cliente** | `client` | Se registra e inicia sesión de forma segura, consulta salidas disponibles, realiza reservas para uno o varios pasajeros, cancela reservas activas propias y consulta su historial junto al avance por etapas de sus viajes. |
| **Sistema** | *(automático)* | Valida autenticación y permisos RBAC por rol, controla disponibilidad atómica de cupos, impide más de un destino `En curso` simultáneo por salida, exige el orden estricto del itinerario, impide finalizar viajes con destinos pendientes/en curso y mantiene el registro histórico (bitácora) de cada actualización con fecha, hora y usuario responsable. |

---

## 2. Requerimientos Funcionales (RF)

### Hito 1: Gestión de destinos turísticos
| ID | Descripción | Prioridad | Criterio de aceptación verificable (Comprobación) |
| :--- | :--- | :---: | :--- |
| **RF-01** | El sistema debe permitir al Administrador registrar nuevos destinos turísticos indicando nombre único, país, descripción y costo base positivo. | Alta | Al ingresar un destino válido (ej. `Santiago`, `Chile`, `$120.000`), el registro persiste en la tabla `destinations` y aparece en el listado general tras reiniciar la aplicación. |
| **RF-02** | El sistema debe permitir al Administrador modificar los datos de un destino existente. | Alta | Al actualizar nombre, país, descripción o costo base de un destino sin colisionar con otro nombre existente, los cambios se guardan en BD y se reflejan al volver a consultarlo. |
| **RF-03** | El sistema debe permitir retirar lógicamente destinos con historial de viajes o eliminarlos físicamente solo si no participan en ningún paquete. | Alta | Si el destino está asociado a uno o más paquetes, el borrado físico es bloqueado y se ofrece su retiro lógico (`is_active = 0`), ocultándolo de nuevos paquetes sin alterar paquetes ni reservas históricas. |
| **RF-04** | El sistema debe permitir consultar por ID, buscar por texto y listar los destinos registrados indicando su estado (`ACTIVO` / `RETIRADO`). | Alta | Al listar o buscar por nombre/país/descripción, la consola despliega la tabla formateada y la cantidad de paquetes asociados a cada destino. |

### Hito 2: Gestión de paquetes turísticos y salidas programadas
| ID | Descripción | Prioridad | Criterio de aceptación verificable (Comprobación) |
| :--- | :--- | :---: | :--- |
| **RF-05** | El sistema debe permitir al Administrador crear paquetes turísticos combinando **al menos dos destinos activos distintos** en un orden explícito de visita (`visit_order`). | Alta | Si se intenta crear un paquete con menos de 2 destinos, con destinos repetidos o retirados, el servicio rechaza la operación; con 2 o más destinos válidos, persiste el itinerario secuencial `1..N`. |
| **RF-06** | El sistema debe permitir al Administrador programar múltiples salidas (`package_departures`) para un mismo paquete en distintas fechas, con precios y cupos independientes. | Alta | Un mismo paquete puede tener una salida en diciembre con 3 cupos a `$520.000` y otra en enero con 10 cupos a `$560.000`, manteniendo disponibilidad y estado (`open`/`closed`) independientes. |
| **RF-07** | El sistema debe calcular automáticamente el costo base sugerido del paquete sumando los costos base de los destinos seleccionados. | Alta | Al seleccionar los destinos del itinerario, `calculate_suggested_cost` entrega exactamente la suma de `base_cost` de cada parada activa. |
| **RF-08** | El sistema debe permitir consultar la oferta de salidas abiertas mostrando itinerario ordenado, fechas (`start_date` ≤ `end_date`), precio por pasajero y cupos disponibles. | Alta | El catálogo muestra todas las salidas en estado `open` con `available_slots > 0`, actualizando los cupos inmediatamente después de cada reserva o cancelación. |

### Hito 3: Acceso seguro, reservas multipasajero y seguimiento del viaje
| ID | Descripción | Prioridad | Criterio de aceptación verificable (Comprobación) |
| :--- | :--- | :---: | :--- |
| **RF-09** | El sistema debe permitir el registro de nuevos clientes validando formato de correo único y fortaleza de contraseña. | Alta | Al registrarse con correo único y clave válida (≥ 8 caracteres, mayúscula, minúscula y número/símbolo), la cuenta se crea con rol `client` y permite autenticarse. |
| **RF-10** | El sistema debe autenticar usuarios verificando sus credenciales y aplicar control de permisos por rol en la capa de servicios. | Alta | Los servicios rechazan con `PermissionDeniedError` cualquier intento de un `client` o usuario no autenticado de ejecutar acciones administrativas o acceder a reservas de terceros. |
| **RF-11** | El sistema debe permitir al Cliente reservar una salida abierta para **uno o varios pasajeros** (`1..N`), registrando nombre y documento de cada pasajero y descontando atómicamente `N` cupos. | Alta | Si `available_slots >= N`, se crea la reserva, sus `N` pasajeros y sus etapas iniciales descontando `N` cupos en una sola transacción (pasando la salida a `closed` si llega a `0`); si `available_slots < N`, se rechaza sin alterar los cupos. |
| **RF-12** | El sistema debe conservar de forma inmutable las condiciones contratadas (`unit_price_snapshot`, `total_paid` e `itinerary_snapshot`) en cada reserva y permitir cancelar reservas activas restituyendo sus cupos. | Alta | Aunque un destino cambie de precio o sea retirado posteriormente, al consultar una reserva anterior y reiniciar el sistema se visualizan el precio e itinerario originales contratados. |
| **RF-13** | El sistema debe permitir al Administrador registrar el avance por etapas (`pending`, `in_progress`, `completed`) conservando fecha y responsable, y consultar pasajeros por paquete, período y estado; y al Cliente consultar dicho avance. | Alta | Al actualizar una etapa, se guarda `updated_at` y `updated_by_user_id`, se sincroniza el estado del pasajero (`pending` → `traveling` → `completed`) y ambos roles visualizan el progreso tras reiniciar. |

### Hito 4 (Ampliación): Gestión operativa por Asistente de Viajes
| ID | Descripción | Prioridad | Criterio de aceptación verificable (Comprobación) |
| :--- | :--- | :---: | :--- |
| **RF-15** | El sistema debe permitir autenticar usuarios con rol **Asistente de Viajes** (`assistant`) y habilitar exclusivamente las operaciones autorizadas para dicho rol en la capa de servicios. | Alta | Al iniciar sesión con una cuenta `assistant`, el sistema despliega el menú operativo del Asistente y rechaza con `PermissionDeniedError` cualquier intento de ejecutar operaciones exclusivas de `admin` (ej. eliminar/retirar destinos o crear paquetes). |
| **RF-16** | El sistema debe permitir al Asistente de Viajes consultar los paquetes turísticos activos y sus respectivas salidas programadas (fechas, precio, cupos totales/disponibles y estado). | Alta | El Asistente visualiza el listado completo de paquetes junto al itinerario ordenado y sus salidas programadas (`open`, `closed`, `completed`, `cancelled`). |
| **RF-17** | El sistema debe permitir al Asistente de Viajes registrar nuevos clientes y asociarlos a una salida programada, considerando la disponibilidad de cupos y registrando al asistente como responsable. | Alta | Si la salida tiene cupos disponibles (`available_slots >= N`), el sistema crea la cuenta `client` (o utiliza un cliente existente), genera la reserva a nombre del cliente descontando `N` cupos atómicamente y guarda el ID del asistente en `responsible_user_id`; si no hay cupos suficientes, rechaza la operación sin alterar datos. |
| **RF-18** | El sistema debe permitir al Asistente de Viajes consultar los pasajeros asociados a un viaje o salida programada específica. | Alta | Al seleccionar una salida, se muestran todos los pasajeros de reservas activas/completadas con su nombre, documento, cliente titular y estado del viaje. |
| **RF-19** | El sistema debe permitir al Asistente de Viajes actualizar el estado de cada destino dentro del itinerario de una salida (`Pendiente` / `pending`, `En curso` / `in_progress`, `Finalizado` / `completed`) respetando el orden establecido y garantizando máximo **un destino `En curso` simultáneamente** por salida. | Alta | El sistema rechaza iniciar un destino `k` si el destino `k-1` no está `Finalizado`, o si ya existe otro destino `En curso` en la misma salida. Cada transición válida persiste el nuevo estado y sincroniza el avance de los pasajeros asociados. |
| **RF-20** | El sistema debe permitir al Asistente de Viajes consultar el seguimiento general del viaje y mantener un registro histórico (bitácora) de todas las actualizaciones realizadas. | Alta | La consulta muestra el estado actual de cada destino en orden de visita, su porcentaje de avance y el historial cronológico (`fecha/hora`, `destino`, `estado anterior`, `estado nuevo`, `responsable` y `observaciones`). |
| **RF-21** | El sistema debe permitir al Asistente de Viajes finalizar una salida/viaje únicamente cuando todos sus destinos se encuentren en estado `Finalizado`. | Alta | Si existe al menos un destino en estado `Pendiente` o `En curso`, el sistema bloquea la finalización informando qué destinos faltan; cuando todos están `Finalizados`, cambia la salida a estado `completed`, actualiza reservas/pasajeros a `completed` y registra el cierre en la bitácora. |

### Transversal: Validación y manejo de errores
| ID | Descripción | Prioridad | Criterio de aceptación verificable (Comprobación) |
| :--- | :--- | :---: | :--- |
| **RF-14** | El sistema debe validar todas las entradas del usuario (campos vacíos, tipos numéricos, fechas incoherentes, documentos duplicados) antes de procesarlas. | Alta | Ante cualquier entrada inválida, el sistema muestra un mensaje comprensible en español y mantiene la ejecución continua del menú sin caídas no controladas. |

---

## 3. Requerimientos No Funcionales (RNF)

| ID | Categoría | Descripción | Prioridad | Criterio de aceptación verificable (Comprobación) |
| :--- | :--- | :--- | :---: | :--- |
| **RNF-01** | Seguridad (Hashing) | Las contraseñas deben almacenarse exclusivamente mediante hashing criptográfico `PBKDF2-HMAC-SHA256` con sal aleatoria de 16 bytes (`hashlib` y `secrets`). | Alta | Al consultar directamente `users.password_hash` en SQLite o MySQL, solo existen hashes con formato `pbkdf2:sha256:100000$<salt>$<hash>` y jamás texto plano. |
| **RNF-02** | Seguridad (RBAC y SQLi) | Los servicios deben verificar sesión y permisos por rol, y los DAOs deben usar exclusivamente consultas SQL parametrizadas (`?` / `%s`). | Alta | Las pruebas unitarias de autorización confirman bloqueo de accesos cruzados en `src/services/` y ninguna consulta SQL concatena entradas de usuario. |
| **RNF-03** | Persistencia Dual | La capa de persistencia debe soportar de forma transparente **SQLite** y **MySQL** alternando únicamente las variables de entorno en `.env`. | Alta | El mismo flujo CRUD de Destinos, Paquetes, Reservas y Seguimiento funciona y persiste datos al reiniciar usando `DB_ENGINE=sqlite` o `DB_ENGINE=mysql`. |
| **RNF-04** | Arquitectura por Capas y POO | El código debe separar estrictamente Presentación (`src/presentation`), Servicios (`src/services`), Dominio POO (`src/domain`) y Persistencia (`src/persistence`). | Alta | `src/presentation` no contiene SQL ni importa `src/persistence`; la conexión reside únicamente en `src/persistence/connection.py`. |
| **RNF-05** | Configuración Segura | Las credenciales y parámetros de conexión deben leerse desde `.env` (ignorado en `.gitignore`), versionando únicamente la plantilla `.env.example`. | Alta | El repositorio contiene `.gitignore` y `.env.example`, sin exponer archivos `.env` ni bases `.db` reales en los commits. |
| **RNF-06** | Convención de Idioma | Todo el código fuente Python y SQL debe escribirse en **inglés**, mientras que todos los mensajes mostrados al usuario deben estar en **español**. | Alta | Paquetes, módulos, clases, métodos, variables, tablas, columnas y estados internos están en inglés; menús, tablas y alertas de consola están 100% en español. |

---

## 4. Revisión de Ambigüedad en Requerimientos con IA (Sprint 1 — Clase 1, Lámina 8)

| Aspecto | Registro de Auditoría del Equipo |
| :--- | :--- |
| **Requerimiento inicial revisado** | Borrador original de `RF-03`: *"El sistema debe permitir eliminar destinos existentes"* y `RF-11`: *"El cliente puede reservar un paquete disponible"*. |
| **Ambigüedad detectada por la IA** | 1. En `RF-03`, *"eliminar"* es ambiguo: si se ejecuta un `DELETE` físico sobre un destino que ya fue utilizado en paquetes o viajes anteriores, se destruye la trazabilidad histórica o falla por integridad referencial. <br>2. En `RF-11`, *"reservar un paquete"* no especifica si la reserva aplica a una fecha/salida concreta ni si un cliente puede reservar varios cupos para distintos pasajeros en una misma operación. |
| **Contraste con el caso Viajes Aventura** | El encargo de la agencia exige explícitamente que *"los viajes anteriores deben conservar su información"* cuando un destino deja de ofrecerse (Hito 1), que un mismo paquete se ofrezca en distintas fechas con cupos propios (Hito 2) y que un cliente pueda reservar para uno o varios pasajeros (Hito 3). |
| **Decisión y justificación** | **Incorporada.** Se reformuló `RF-03` diferenciando **retiro lógico** (`is_active = 0` + `ON DELETE RESTRICT`) frente a eliminación física solo sin dependencias; y se desglosaron `RF-06` y `RF-11` para modelar salidas programadas (`package_departures`) y reservas multipasajero atómicas (`1..N`). |

---

## 5. Evolución del Modelo de Base de Datos

- **Borrador Inicial (Hito 1 — Modelo v1):** Conservado como evidencia histórica de la Clase 1 en [`docs/plantilla BDD.jpg`](./plantilla%20BDD.jpg).
- **Modelo Físico Integrado Definitivo (Sprints 2 y 3 — Modelo v2 de 8 tablas en inglés):** Documentado y validado en [`docs/validacion_bd.md`](./validacion_bd.md) y diagramado en [`docs/diagrams/07_modelo_fisico_v2.svg`](./diagrams/07_modelo_fisico_v2.svg).
- **Ampliación Asistente de Viajes (Etapa 3):** Incorpora el rol `assistant` en `users`, el estado `completed` en `package_departures`, el seguimiento secuencial por salida (`departure_stages`) y la bitácora inmutable de cambios (`departure_stage_logs`).

---

## 6. Reglas de Negocio y Transición de Estados — Asistente de Viajes

### 6.1. Reglas de Negocio Incorporadas
| Código | Regla de Negocio | Mecanismo de cumplimiento |
| :--- | :--- | :--- |
| **RN-01** | El Asistente debe contar con los permisos necesarios para realizar sus operaciones. | Guardia `require_assistant_or_admin` en `src/services/authorization.py`; bloqueo de acciones exclusivas de `admin` y de accesos no autenticados. |
| **RN-02** | No se podrán registrar pasajeros cuando no existan cupos disponibles. | Validación transaccional `available_slots >= N` en la salida antes de insertar reserva y pasajeros. |
| **RN-03** | No podrá existir más de un destino `En curso` simultáneamente dentro de una misma salida. | Validación previa en servicio/DAO verificando que no exista otra etapa de la misma salida con `stage_status = 'in_progress'`. |
| **RN-04** | Los destinos deberán realizarse respetando el orden establecido en el itinerario. | Verificación de `visit_order`: para iniciar la etapa `k` (`k > 1`), la etapa `k-1` debe estar en `completed` (`Finalizado`). |
| **RN-05** | El viaje solo podrá finalizar cuando todos sus destinos se encuentren finalizados. | Verificación en `finalize_trip`: `COUNT(etapas != 'completed') == 0` antes de marcar la salida como `completed`. |
| **RN-06** | El sistema deberá mantener un registro de las actualizaciones realizadas. | Inserción automática en la bitácora `departure_stage_logs` con `departure_id`, `package_destination_id`, `previous_status`, `new_status`, `updated_by_user_id`, `updated_at` y `notes`. |

### 6.2. Estados Válidos de cada Destino dentro del Itinerario
| Estado visible (Español) | Valor interno (BD/Código) | Significado |
| :--- | :---: | :--- |
| **Pendiente** | `pending` | El destino aún no ha sido visitado. |
| **En curso** | `in_progress` | El destino se encuentra actualmente en ejecución (máximo 1 por salida). |
| **Finalizado** | `completed` | La visita al destino ha concluido. |

### 6.3. Ejemplo de Secuencia Válida (Paquete de 3 Destinos)
| Momento del viaje | Destino 1 (`visit_order = 1`) | Destino 2 (`visit_order = 2`) | Destino 3 (`visit_order = 3`) | Estado de la salida |
| :--- | :---: | :---: | :---: | :---: |
| Antes de iniciar | Pendiente | Pendiente | Pendiente | `open` / `closed` |
| Inicio del viaje | **En curso** | Pendiente | Pendiente | `open` / `closed` |
| Primer destino completado | Finalizado | **En curso** | Pendiente | `open` / `closed` |
| Segundo destino completado | Finalizado | Finalizado | **En curso** | `open` / `closed` |
| Término del viaje | Finalizado | Finalizado | Finalizado | **`completed` (Finalizado)** |
