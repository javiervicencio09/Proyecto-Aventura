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
- **Objetivo del sistema:** Construir una aplicación en Python organizada bajo arquitectura por capas y POO segura, con persistencia relacional intercambiable entre **SQLite** y **MySQL**, control de acceso basado en roles (`admin` y `client`) y preservación inmutable del historial comercial.
- **Alcance implementado:** Cubre íntegramente los tres hitos funcionales para los roles **Administrador** y **Cliente**, excluyendo pasarelas de pago bancarias externas y centralizando la operación en una interfaz de consola en español sobre código fuente e identificadores SQL 100% en inglés.

### 1.2. Resumen de Requerimientos Priorizados y Criterios de Aceptación
- **Decisión del equipo:** Formular `14` Requerimientos Funcionales (`RF-01` a `RF-14`) y `6` Requerimientos No Funcionales (`RNF-01` a `RNF-06`) priorizados y asociados a criterios de aceptación observables en consola y base de datos.
- **Evidencia del proyecto:** Matriz completa en [`docs/requerimientos.md`](./requerimientos.md).
- **Resultado comprobado:** Cada requerimiento cuenta con validación automatizada en [`tests/test_layers.py`](../tests/test_layers.py), destacando:
  - *Hito 1 (`RF-01..04`):* Alta, consulta, búsqueda, edición, retiro lógico (`is_active = 0`) y bloqueo de eliminación física si el destino participa en paquetes.
  - *Hito 2 (`RF-05..08`):* Paquetes con ≥ 2 destinos activos ordenados (`visit_order`), cálculo automático de costo base y múltiples salidas programadas (`package_departures`).
  - *Hito 3 (`RF-09..14`):* Registro/login con hashing `PBKDF2-HMAC-SHA256`, permisos en servicios, reserva atómica para `1..N` pasajeros con snapshot histórico, avance por etapas con responsable/fecha y reporte filtrado de pasajeros.

---

## 2. Modelos de la Solución

- **Necesidad de la agencia:** Asegurar que las reglas operativas de destinos, paquetes y reservas se representen sin contradicciones desde el flujo de negocio hasta las tablas físicas.
- **Decisión del equipo:** Modelar la solución en cuatro perspectivas sincronizadas (`3 BPMN`, `1 UML de Casos de Uso`, `1 UML de Clases` en inglés coherente 1:1 con `src/domain/` y `1 Modelo Físico v2` de 8 tablas).
- **Evidencia del proyecto:** Fuentes editables `.drawio` e imágenes `.svg` en [`docs/diagrams/`](./diagrams/), detalladas en [`docs/modelos_y_arquitectura.md`](./modelos_y_arquitectura.md) y [`docs/validacion_bd.md`](./validacion_bd.md).

### 2.1. Procesos BPMN de los Tres Hitos
1. **Gestión de Destinos:** ![BPMN 1](./diagrams/01_bpmn_gestion_destinos.svg)
2. **Preparación de Paquetes y Salidas:** ![BPMN 2](./diagrams/02_bpmn_preparacion_paquetes.svg)
3. **Reservas Multipasajero y Seguimiento:** ![BPMN 3](./diagrams/03_bpmn_reservas_y_seguimiento.svg)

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

## 4. Gestión del Proyecto (Jira, Rol Individual y Flujo Git / GitHub)

- **Necesidad de la agencia y del proyecto:** Organizar el desarrollo incremental en 3 Sprints asegurando trazabilidad completa entre requerimientos, diseño, código por capas y control de versiones estructurado.
- **Decisión de gestión:**
  - **Ejecución individual integral:** El proyecto fue desarrollado de forma individual por **Javier Vicencio Zamora**, asumiendo la responsabilidad completa de arquitectura, modelado (BPMN, UML y BD), implementación por capas, pruebas automatizadas y documentación técnica.
  - **Organización en Jira (`VA-1` a `VA-15`):** Tablero estructurado en `Por hacer → En progreso → Hecho` cubriendo los tres Sprints:
    - *Sprint 1 (Hito 1):* `VA-1` (Requerimientos), `VA-2` (Plantilla BDD), `VA-3` (Revisión diseño), `VA-4` (Base proyecto), `VA-5` (Probar SQLite).
    - *Sprint 2 (Diseño integrado y CRUD):* `VA-6` (Finalizar y validar BD v2), `VA-7` (Tres procesos BPMN), `VA-8` (UML casos de uso), `VA-9` (UML clases y arquitectura), `VA-10` (CRUD de Destinos).
    - *Sprint 3 (Integración y cierre):* `VA-11` (Paquetes, salidas y reservas), `VA-12` (Autenticación y permisos por rol en servicios), `VA-13` (Seguimiento del viaje e historial), `VA-14` (Pruebas de calidad, corrección de fallos y auditoría IA), `VA-15` (Actualización documental, alineación de modelos e Informe Técnico).
  - **Protocolo de ramas y Pull Requests en GitHub:** Uso estricto de ramas temáticas con la convención oficial `prefijo/clave-jira-descripcion` (`docs/va-7-...`, `docs/va-8-...`, `docs/va-9-...`, `feature/va-11-...`, `feature/va-12-...`, `feature/va-13-...`, `fix/va-14-...`, `docs/va-15-...`) integradas hacia `main` mediante Pull Requests en GitHub (sin push directo a `main`).
- **Evidencia del proyecto:** Historial de ramas temáticas (`docs/...`, `feature/...`, `fix/...`), commits atómicos por requerimiento y Pull Requests integrados en https://github.com/javiervicencio09/Proyecto-Aventura/pulls.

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
- **Dependencias ([`requirements.txt`](../requirements.txt)):** `python-dotenv>=1.0.0`, `PyMySQL>=1.1.0` (sobre Python 3.10+).
- **Preparación y ejecución reproducible:**
  1. Clonar el repositorio e instalar dependencias: `pip install -r requirements.txt`.
  2. Copiar plantilla de entorno: `copy .env.example .env` (configurar `DB_ENGINE=sqlite` o `DB_ENGINE=mysql`).
  3. Ejecutar pruebas automatizadas: `python -m unittest tests/test_layers.py -v` (`9 tests OK`).
  4. Iniciar el sistema interactivo: `python main.py` (instrucciones detalladas y credenciales semilla en [`README.md`](../README.md)).
