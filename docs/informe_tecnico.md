# Informe Técnico — Sistema Integrado Viajes Aventura

**Asignatura:** Programación Orientada a Objeto Seguro (`TI3021` — Unidad 4)  
**Proyecto:** Sistema de Gestión de Destinos, Paquetes, Reservas y Seguimiento — *Viajes Aventura*  
**Integrante:** Javier Vicencio Zamora (`javier.vicencio09@inacapmail.cl`)  
**Repositorio GitHub:** https://github.com/javiervicencio09/Proyecto-Aventura.git  

> **Regla conductora de este informe:** Cada apartado articula explícitamente la **necesidad de la agencia**, la **decisión técnica del equipo**, la **evidencia concreta en el proyecto** y el **resultado comprobado**.

---

## 1. Problema y Requerimientos

### 1.1. Problema, Objetivo y Alcance
- **Necesidad de la agencia:** La agencia turística *Viajes Aventura* requería reemplazar registros dispersos por un sistema persistente y seguro capaz de mantener un catálogo reutilizable de destinos conservando viajes históricos (Hito 1), armar paquetes con al menos dos destinos ordenados y múltiples fechas de salida con cupos propios (Hito 2), y gestionar reservas multipasajero autenticadas con seguimiento por etapas y reportes por período/estado (Hito 3).
- **Objetivo del sistema:** Construir una aplicación en Python organizada bajo arquitectura por capas y POO segura, con persistencia relacional intercambiable entre **SQLite** y **MySQL**, control de acceso basado en roles (`admin`, `assistant` y `client`) y preservación inmutable del historial comercial.
- **Alcance implementado:** Cubre íntegramente los tres hitos funcionales y la ampliación operativa del rol **Asistente de Viajes** (`admin`, `assistant` y `client`), excluyendo pasarelas de pago bancarias externas y centralizando la operación en una interfaz de consola en español sobre código fuente e identificadores SQL 100% en inglés.

### 1.2. Resumen de Requerimientos Priorizados y Criterios de Aceptación
- **Decisión del equipo:** Formular `21` Requerimientos Funcionales (`RF-01` a `RF-21`) y `6` Requerimientos No Funcionales (`RNF-01` a `RNF-06`) priorizados y asociados a criterios de aceptación observables en consola y base de datos.
- **Evidencia del proyecto:** Matriz completa en [`docs/requerimientos.md`](./requerimientos.md).
- **Resultado comprobado:** Cada requerimiento cuenta con validación automatizada en [`tests/test_layers.py`](../tests/test_layers.py), destacando:
  - *Hito 1 (`RF-01..04`):* Alta, consulta, búsqueda, edición, retiro lógico (`is_active = 0`) y bloqueo de eliminación física si el destino participa en paquetes.
  - *Hito 2 (`RF-05..08`):* Paquetes con ≥ 2 destinos activos ordenados (`visit_order`), cálculo automático de costo base y múltiples salidas programadas (`package_departures`).
  - *Hito 3 (`RF-09..14`):* Registro/login con hashing `PBKDF2-HMAC-SHA256`, permisos en servicios, reserva atómica para `1..N` pasajeros con snapshot histórico, avance por etapas con responsable/fecha y reporte filtrado de pasajeros.
  - *Sprint 4 — Asistente de Viajes (`RF-15..21`):* Autenticación RBAC del rol `assistant`, consulta de salidas/pasajeros, registro y asociación de clientes validando cupos antes de crear cuentas, avance secuencial estricto por destino (`Pendiente` → `En curso` → `Finalizado`) con máximo 1 destino `En curso` por salida, bitácora histórica (`departure_stage_logs`) y cierre del viaje condicionado a que todos los destinos estén finalizados.

---

## 2. Modelos de la Solución

- **Necesidad de la agencia:** Asegurar que las reglas operativas de destinos, paquetes y reservas se representen sin contradicciones desde el flujo de negocio hasta las tablas físicas.
- **Decisión del equipo:** Modelar la solución en cuatro perspectivas sincronizadas (`3 BPMN`, `1 UML de Casos de Uso`, `1 UML de Clases` en inglés coherente 1:1 con `src/domain/` y `1 Modelo Físico v2` de 8 tablas).
- **Evidencia del proyecto:** Fuentes editables `.drawio` e imágenes `.svg` en [`docs/diagrams/`](./diagrams/), detalladas en [`docs/modelos_y_arquitectura.md`](./modelos_y_arquitectura.md) y [`docs/validacion_bd.md`](./validacion_bd.md).

### 2.1. Procesos BPMN de los Hitos y del Asistente de Viajes
1. **Gestión de Destinos:** ![BPMN 1](./diagrams/01_bpmn_gestion_destinos.svg)
2. **Preparación de Paquetes y Salidas:** ![BPMN 2](./diagrams/02_bpmn_preparacion_paquetes.svg)
3. **Reservas Multipasajero y Seguimiento:** ![BPMN 3](./diagrams/03_bpmn_reservas_y_seguimiento.svg)
4. **Asistente de Viajes (Seguimiento Secuencial):** ![BPMN 4](./diagrams/08_bpmn_asistente_viajes.svg)

### 2.2. Diagrama UML de Casos de Uso Integrado
Define el límite del sistema y las operaciones habilitadas para **Administrador** y **Cliente**:

![UML Casos de Uso](./diagrams/04_uml_casos_de_uso.svg)

### 2.3. Diagrama UML de Clases Integrado
Refleja las 8 entidades POO de `src/domain/` (`User`, `Destination`, `TravelPackage`, `ItineraryStop`, `PackageDeparture`, `Reservation`, `Passenger`, `TripProgress`), sus operaciones y multiplicidades (`TravelPackage 1 ◆── 2..* ItineraryStop`, `Reservation 1 ◆── 1..* Passenger`):

![UML de Clases](./diagrams/05_uml_clases.svg)

### 2.4. Modelo Físico de Base de Datos (v2)
Implementa las 8 tablas normalizadas con claves primarias, claves foráneas (`ON DELETE RESTRICT` / `CASCADE`), restricciones `CHECK` e índices para SQLite y MySQL:

![Modelo Físico v2](./diagrams/07_modelo_fisico_v2.svg)

- **Resultado comprobado:** El modelo v2 responde con exactitud las **10 preguntas de validación** y el **Mini Desafío de 3 cupos** utilizando [`docs/sql/sample_data_v2.sql`](./sql/sample_data_v2.sql) (ver resultados SQL en [`docs/validacion_bd.md`](./validacion_bd.md)).

---

## 3. Arquitectura y Seguridad

- **Necesidad de la agencia:** Proteger credenciales de clientes, impedir que un cliente ejecute operaciones administrativas o altere reservas ajenas, evitar inyección SQL y permitir migrar entre SQLite local y un servidor MySQL sin reescribir reglas de negocio.
- **Decisión del equipo:** Implementar una **arquitectura estricta de 4 capas** con código Python y SQL en inglés (`RNF-06`) y mensajes al usuario en español:

![Arquitectura por Capas](./diagrams/06_arquitectura_por_capas.svg)

1. **Presentación ([`src/presentation/`](../src/presentation)):** `ConsoleApplication` y `console_ui.py` capturan entradas validadas y muestran tablas en español sin importar jamás `src/persistence`.
2. **Servicios / Negocio ([`src/services/`](../src/services)):** `AuthService`, `DestinationService`, `PackageService`, `ReservationService` y `TripProgressService` aplican las reglas de los casos de uso e invocan los guardias RBAC (`require_authenticated`, `require_admin`, `require_owner_or_admin`) en [`authorization.py`](../src/services/authorization.py).
3. **Dominio ([`src/domain/`](../src/domain)):** Entidades `@dataclass` encapsulan invariantes de negocio y [`security.py`](../src/domain/security.py) aplica hashing **`PBKDF2-HMAC-SHA256`** (`100.000` iteraciones, sal criptográfica aleatoria de 16 bytes con `secrets.token_bytes` y comparación en tiempo constante `secrets.compare_digest`).
4. **Persistencia ([`src/persistence/`](../src/persistence)):** [`connection.py`](../src/persistence/connection.py) centraliza la lectura de `.env` (manteniendo `.env` fuera de Git mediante `.gitignore` y versionando `.env.example`) y los 5 DAOs ejecutan consultas 100% parametrizadas (`?` en SQLite, `%s` en PyMySQL) y transacciones atómicas.

- **Resultado comprobado:** Los tests `test_02` y `test_04` demuestran que ninguna contraseña se guarda en texto plano, que el rol obsoleto `operador` es rechazado y que cualquier acceso sin permisos en la capa de servicios lanza `PermissionDeniedError`.

---

## 4. Gestión del Proyecto (Jira, Backlogs, Cronograma y Pull Requests)

- **Necesidad de la agencia y del proyecto:** Planificar y ejecutar el desarrollo de manera ágil a lo largo de 4 semanas (Semanas 15 a 18), asegurando trazabilidad verificable entre el levantamiento de requerimientos, los entregables por Sprint, las tarjetas en Jira y el control de versiones en GitHub.
- **Decisión de gestión:**
  - **Ejecución individual integral:** El proyecto fue desarrollado íntegramente por **Javier Vicencio Zamora** (`Líder de Proyecto, Analista de Diseño, Desarrollador Backend/CLI, QA y Documentación`), gestionando el tablero ágil en Jira (`Por hacer → En curso → Listo`) y aplicando control de cambios mediante ramas temáticas y Pull Requests hacia `main`.

### 4.1. Product Backlog Priorizado (Trazabilidad Jira `VA-1` a `VA-15`)

| Clave Jira | Historia / Actividad del Product Backlog | Prioridad | Requerimientos Asociados | Sprint | Estado |
| :---: | :--- | :---: | :--- | :---: | :---: |
| **VA-1** | Redactar requerimientos funcionales y no funcionales verificables | Alta | `RF-01..RF-14`, `RNF-01..RNF-06` | Sprint 1 | Listo |
| **VA-2** | Crear plantilla inicial de Base de Datos (v1) | Media | `RNF-03`, `RNF-04` | Sprint 1 | Listo |
| **VA-3** | Revisar y subir diseño inicial a `docs/` | Media | `RNF-04`, `RNF-05` | Sprint 1 | Listo |
| **VA-4** | Preparar estructura base del proyecto por capas y `.env` | Media | `RNF-04`, `RNF-05`, `RNF-06` | Sprint 1 | Listo |
| **VA-5** | Probar conexión repetible con SQLite desde `README.md` | Media | `RNF-03` | Sprint 1 | Listo |
| **VA-6** | Finalizar y validar Modelo Físico de BD v2 (10 preguntas + scripts) | Alta | `RF-01..RF-13`, `RNF-03` | Sprint 2 | Listo |
| **VA-7** | Modelar los tres procesos BPMN (Destinos, Paquetes y Reservas) | Media | `RF-01..RF-13` | Sprint 2 | Listo |
| **VA-8** | Elaborar el UML de Casos de Uso integrado (`admin` y `client`) | Media | `RF-01..RF-13`, `RNF-02` | Sprint 2 | Listo |
| **VA-9** | Elaborar el UML de Clases en inglés y definir la arquitectura de 4 capas | Alta | `RNF-04`, `RNF-06` | Sprint 2 | Listo |
| **VA-10** | Implementar el CRUD completo de Destinos con retiro lógico | Alta | `RF-01..RF-04`, `RF-14` | Sprint 2 | Listo |
| **VA-11** | Completar paquetes (≥ 2 destinos), salidas programadas y reservas multipasajero | Alta | `RF-05..RF-08`, `RF-11`, `RF-12` | Sprint 3 | Listo |
| **VA-12** | Integrar autenticación `PBKDF2` y permisos por rol en servicios | Alta | `RF-09`, `RF-10`, `RNF-01`, `RNF-02` | Sprint 3 | Listo |
| **VA-13** | Incorporar seguimiento del viaje por etapas, historial y reporte filtrado | Alta | `RF-12`, `RF-13` | Sprint 3 | Listo |
| **VA-14** | Ejecutar pruebas de calidad, corregir fallos y documentar auditoría con IA | Alta | `RF-14`, `RNF-01..RNF-06` | Sprint 3 | Listo |
| **VA-15** | Actualizar documentación, alinear modelos v2 y redactar Informe Técnico | Alta | Trazabilidad integral ES4 | Sprint 3 | Listo |
| **VA-16** | Análisis de requerimientos (`RF-15..21`), actores y reglas del Asistente de Viajes | Alta | `RF-15..RF-21`, `RN-01..RN-06` | Sprint 4 | Listo |
| **VA-17** | Modelar diagrama BPMN del Asistente de Viajes y explicar el proceso | Alta | `RF-15..RF-21` | Sprint 4 | Listo |
| **VA-18** | Actualizar BD (`departure_stages`, `departure_stage_logs`, rol `assistant`) y dominio | Alta | `RF-15`, `RF-19..RF-21`, `RNF-03` | Sprint 4 | Listo |
| **VA-19** | Implementar servicios, RBAC (`require_assistant_or_admin`) y reglas secuenciales | Alta | `RF-15..RF-21`, `RN-01..RN-06` | Sprint 4 | Listo |
| **VA-20** | Agregar menú de consola del Asistente con retornos estrictos del BPMN | Media | `RF-15..RF-21`, `RF-14` | Sprint 4 | Listo |
| **VA-21** | Ampliar suite a 12 pruebas automatizadas y validar en MySQL (WampServer) y SQLite | Alta | `RF-15..RF-21`, `RNF-01..RNF-06` | Sprint 4 | Listo |
| **VA-22** | Alinear diagramas UML/BD, `README.md` e Informe Técnico final | Media | Trazabilidad integral Sprint 4 | Sprint 4 | En revisión |

### 4.2. Sprint Backlog y Cronograma de Entregas (Semanas 15 a 18)

| Iteración | Período | Objetivo del Sprint | Tarjetas Jira | Entregables Verificados |
| :--- | :---: | :--- | :---: | :--- |
| **Sprint 1 (Hito 1)** | Semana 15 | Análisis de requerimientos, borrador de BD y base por capas con SQLite. | `VA-1` a `VA-5` | Matriz ERS en `docs/requerimientos.md`, `plantilla BDD.jpg`, `.env.example`, `.gitignore`, conexión SQLite verificada. |
| **Sprint 2 (Diseño + CRUD)** | Semana 16 | Diseño integrado BPMN/UML/BD v2 y primer CRUD completo por capas. | `VA-6` a `VA-10` | `docs/diagrams/` (`.drawio` + `.svg`), `docs/validacion_bd.md` (10 preguntas), scripts SQLite/MySQL y CRUD de Destinos. |
| **Sprint 3 (Integración)** | Semanas 17–18 | Integrar paquetes, salidas, reservas multipasajero, RBAC, seguimiento, pruebas e informe. | `VA-11` a `VA-15` | Sistema integrado en inglés (`src/`), UI en español, `9/9` tests OK, bitácora IA/pruebas, PRs fusionados e Informe Técnico. |
| **Sprint 4 (Asistente de Viajes)** | Ampliación U4 | Incorporar rol `assistant`, BPMN secuencial, tablas de seguimiento/bitácora, menú operativo y pruebas duales. | `VA-16` a `VA-22` | `RF-15..21`, `08_bpmn_asistente_viajes`, `DepartureStageDAO`, `_show_assistant_menu`, `12/12` tests OK en MySQL (WampServer) y SQLite. |
| **Cierre y Defensa** | Semana 18 | Carga final en plataforma AAI y defensa argumentativa individual. | Cierre ES4 | Informe técnico exportado en AAI (antes de 23:00 hrs) y defensa técnica de arquitectura, seguridad, BD y uso de IA. |

### 4.3. Evidencia de Ramas y Pull Requests Fusionados hacia `main`

Todas las entregas de diseño, código y documentación posteriores al Sprint 2 siguieron la convención `prefijo/clave-jira-descripcion` y se integraron a `main` mediante **Pull Requests con merge commit** (sin push directo):

| Tarjeta Jira | Rama Temática | Commit | Merge en `main` | Enlace Directo al Pull Request en GitHub |
| :---: | :--- | :---: | :---: | :--- |
| **VA-7** | `docs/va-7-model-bpmn-processes` | `c0378f3` | `551e71b` | https://github.com/javiervicencio09/Proyecto-Aventura/pull/1 |
| **VA-8** | `docs/va-8-uml-use-cases` | `9889733` | `964d42e` | https://github.com/javiervicencio09/Proyecto-Aventura/pull/2 |
| **VA-9** | `docs/va-9-uml-classes-and-architecture` | `8ea363d` | `22b6c27` | https://github.com/javiervicencio09/Proyecto-Aventura/pull/3 |
| **VA-10** | *(Commit previo de CRUD Destinos en `main`)* | `7705cd8` | `7705cd8` | https://github.com/javiervicencio09/Proyecto-Aventura/commit/7705cd8801e1904e7da59bf0477bd069cf63372c |
| **VA-11** | `feature/va-11-packages-departures-and-reservations` | `d7a809a` | `a3761af` | https://github.com/javiervicencio09/Proyecto-Aventura/pull/4 |
| **VA-12** | `feature/va-12-auth-and-role-permissions` | `d5c0d3e` | `59639df` | https://github.com/javiervicencio09/Proyecto-Aventura/pull/5 |
| **VA-13** | `feature/va-13-trip-progress-and-history` | `f438bd1` | `350c0b3` | https://github.com/javiervicencio09/Proyecto-Aventura/pull/6 |
| **VA-14** | `fix/va-14-quality-tests-bugfixes-and-ai-audit` | `0fc30ef` | `5de6c4f` | https://github.com/javiervicencio09/Proyecto-Aventura/pull/7 |
| **VA-15** | `docs/va-15-align-docs-models-and-technical-report` | `f70830e` | `9e1cb7b` | https://github.com/javiervicencio09/Proyecto-Aventura/pull/8 |
| **VA-15** | `docs/va-15-complete-technical-report` | `029e6bb` | `bbace75` | https://github.com/javiervicencio09/Proyecto-Aventura/pull/9 |
| **VA-14** | `fix/va-14-mysql-slot-closing-order` | `f0f0fe0` | `1f7d458` | https://github.com/javiervicencio09/Proyecto-Aventura/pull/10 |
| **VA-15** | `docs/va-15-env-example-wampserver` | `278917e` | `819ece2` | https://github.com/javiervicencio09/Proyecto-Aventura/pull/11 |
| **VA-14** | `fix/va-14-clean-unnecessary-comments` | `76792cb` | `062bcc1` | https://github.com/javiervicencio09/Proyecto-Aventura/pull/12 |
| **VA-15** | `fix/va-15-fix-diagram-layout-and-svg` | `21afdda` | `b7cbb6d` | https://github.com/javiervicencio09/Proyecto-Aventura/pull/13 |
| **VA-15** | `docs/va-15-final-release-sync` | `087f951` | `48f73df` | https://github.com/javiervicencio09/Proyecto-Aventura/pull/14 |
| **VA-16** | `docs/va-16-assistant-requirements-and-actors` | `51ef8f3` | `e58e736` | https://github.com/javiervicencio09/Proyecto-Aventura/pull/15 |
| **VA-17** | `docs/va-17-bpmn-travel-assistant` | `de5710f` | `b550809` | https://github.com/javiervicencio09/Proyecto-Aventura/pull/16 |
| **VA-17** | `docs/va-17-update-bpmn-diagram` | `4fc93c6` | `3830ccd` | https://github.com/javiervicencio09/Proyecto-Aventura/pull/17 |
| **VA-18** | `feature/va-18-assistant-db-and-domain` | `39a247f` | `a7fc2ea` | https://github.com/javiervicencio09/Proyecto-Aventura/pull/18 |
| **VA-19** | `feature/va-19-assistant-services-and-rules` | `f4a2903` | `ca125f5` | https://github.com/javiervicencio09/Proyecto-Aventura/pull/19 |
| **VA-20** | `feature/va-20-assistant-console-menu` | `2f147f7` | `417f111` | https://github.com/javiervicencio09/Proyecto-Aventura/pull/20 |
| **VA-21** | `feature/va-21-assistant-tests` | `ca2133d` | `d92c93f` | https://github.com/javiervicencio09/Proyecto-Aventura/pull/21 |

- **Resultado comprobado:** El historial de `main` conserva íntegra la trazabilidad de cada historia de Jira mediante commits de fusión verificables en GitHub (`Commits` y `Pull Requests` cerrados/merged).

---

## 5. Pruebas, Correcciones y Uso Crítico de IA

- **Necesidad de la agencia:** Demostrar que cupos, permisos, precios históricos y avances de viaje funcionan sin pérdida de datos ante entradas erróneas o reinicios del programa.
- **Decisión del equipo:** Combinar una suite automatizada de 9 pruebas integrales ([`tests/test_layers.py`](../tests/test_layers.py)), un laboratorio sistemático de fallos/correcciones y **tres auditorías críticas con IA** (una por Sprint) contrastadas siempre contra las reglas del negocio.
- **Evidencia del proyecto:** Bitácora detallada en [`docs/pruebas_y_auditoria_ia.md`](./pruebas_y_auditoria_ia.md).
- **Resumen de resultados comprobados:**
  1. **Control de cupos (Mini Desafío 3 cupos):** Ana reserva 2 → confirmada (queda 1); Pedro solicita 2 → rechazada sin descontar (queda 1); Sofía reserva 1 → confirmada (quedan 0 y la salida pasa a `closed`). Al cancelar Sofía, el cupo vuelve a `1` y la salida reabre a `open`.
  2. **Correcciones aplicadas:** Se corrigió el parseo numérico de montos con punto decimal en `console_ui.py`, se unificó en una sola transacción SQL el descuento de cupos con el alta de reserva/pasajeros/etapas, se movió la validación de propiedad de reservas a `ReservationService` y se reparó la columna `Correo` en el listado administrativo.
  3. **Auditorías con IA justificadas:**
     - *Sprint 1 (Requerimientos):* Separación entre retiro lógico de destinos con historial y eliminación física sin uso (`RF-03`), y modelado explícito de salidas multipasajero (`RF-06`, `RF-11`).
     - *Sprint 2 (Diseño BD):* Incorporación de `package_departures` y snapshots inmutables (`unit_price_snapshot`, `itinerary_snapshot`) en `reservations`.
     - *Sprint 3 (Código/Casos límite):* Bloqueo de documentos de identidad duplicados en una misma reserva multipasajero y bloqueo de actualizaciones de etapas sobre reservas canceladas.

---

## 6. Entrega Técnica e Instrucciones de Ejecución

- **Repositorio GitHub:** https://github.com/javiervicencio09/Proyecto-Aventura.git
- **Dependencias ([`requirements.txt`](../requirements.txt)):** `python-dotenv>=1.0.0`, `PyMySQL>=1.1.0` (sobre Python 3.10+ y librerías estándar oficiales `hashlib`, `secrets`, `sqlite3`, `unittest`).
- **Preparación y ejecución reproducible (SQLite y MySQL):**
  1. Clonar el repositorio e instalar dependencias: `pip install -r requirements.txt`.
  2. Copiar plantilla de entorno: `copy .env.example .env` y seleccionar el motor (`DB_ENGINE=sqlite` con `DB_NAME=viajes_aventura.db`, o `DB_ENGINE=mysql` cargando [`docs/sql/schema_mysql.sql`](./sql/schema_mysql.sql) en WampServer/XAMPP MySQL).
  3. Ejecutar la suite automatizada de pruebas por capas: `python -m unittest tests/test_layers.py -v` (**Resultado verificado en MySQL/WampServer y SQLite: `Ran 12 tests ... OK`**).
  4. Iniciar el sistema interactivo en consola: `python main.py` (guía completa de demostración y credenciales semilla en [`README.md`](../README.md)).

---

## 7. Referencias Bibliográficas

1. Sánchez Palacio, A. (2025). *ChatGPT y OpenAI: desarrollo y uso de herramientas de inteligencia artificial generativa*. RA-MA Editorial.
2. Jiménez de Parga, C. (2021). *UML: arquitectura de aplicaciones en Java, C++ y Python* (1st ed.). RA-MA.
3. Cuevas Álvarez, A. (2016). *Python 3*. RA-MA Editorial.
4. Python Software Foundation. (2025). *The Python Standard Library: `hashlib`, `secrets`, `sqlite3` y `unittest`*. https://docs.python.org/3/library/
