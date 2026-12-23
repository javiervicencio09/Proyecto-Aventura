# Proyecto Viajes Aventura — Sistema Integrado de Gestión Turística

Aplicación para la agencia **"Viajes Aventura"** (*TI3021 — Unidad 4: Programación Orientada a Objeto Seguro*), desarrollada en Python bajo una **arquitectura de 4 capas**, con **código fuente y SQL en inglés**, **interfaz de usuario en español**, control de acceso por rol en los servicios (`admin`, `assistant` y `client`), hashing criptográfico `PBKDF2-HMAC-SHA256` y persistencia relacional dual en **SQLite** y **MySQL**.

---

## 🏛️ Arquitectura por Capas y Estructura del Repositorio

```text
Proyecto-Aventura/
│
├── .env.example                    # Plantilla de variables de entorno (versionada en Git)
├── .env                            # Configuración real local (excluida en .gitignore)
├── .gitignore                      # Exclusión de .env, *.db, .venv y cachés
├── requirements.txt                # Dependencias oficiales (python-dotenv, PyMySQL)
├── README.md                       # Guía de instalación, configuración y demostración
├── main.py                         # Punto de entrada principal de la aplicación
│
├── docs/                           # DOCUMENTACIÓN, MODELOS E INFORME TÉCNICO
│   ├── requerimientos.md           # ERS (RF/RNF verificables) + Auditoría IA Sprint 1
│   ├── validacion_bd.md            # Modelo Físico v2, 10 preguntas SQL + Auditoría IA Sprint 2
│   ├── modelos_y_arquitectura.md   # 3 BPMN, Casos de Uso, Clases UML justificadas y Capas
│   ├── pruebas_y_auditoria_ia.md   # Laboratorio de pruebas/fallos + Auditoría IA Sprint 3
│   ├── informe_tecnico.md          # Informe Técnico Grupal completo (6 secciones)
│   ├── plantilla BDD.jpg           # Evidencia histórica del borrador de BD v1 (Sprint 1)
│   ├── diagrams/                   # Diagramas editables (.drawio) e imágenes renderizadas (.svg)
│   │   ├── 01_bpmn_gestion_destinos.{drawio,svg}
│   │   ├── 02_bpmn_preparacion_paquetes.{drawio,svg}
│   │   ├── 03_bpmn_reservas_y_seguimiento.{drawio,svg}
│   │   ├── 04_uml_casos_de_uso.{drawio,svg}
│   │   ├── 05_uml_clases.{drawio,svg}
│   │   ├── 06_arquitectura_por_capas.{drawio,svg}
│   │   ├── 07_modelo_fisico_v2.{drawio,svg}
│   │   └── 08_bpmn_asistente_viajes.{drawio,svg}
│   └── sql/                        # Scripts DDL v2 y datos de validación con hashes reales
│       ├── schema_sqlite.sql
│       ├── schema_mysql.sql
│       └── sample_data_v2.sql
│
├── src/
│   ├── presentation/               # 1. CAPA DE PRESENTACIÓN (CLI en español, sin SQL ni DAOs)
│   │   ├── console_ui.py           # Tablas ASCII, parseo numérico seguro y captura de entradas
│   │   └── main_menu.py            # Flujos completos de Administrador, Cliente y Catálogo Público
│   │
│   ├── services/                   # 2. CAPA DE SERVICIOS / NEGOCIO (Reglas + Permisos RBAC)
│   │   ├── authorization.py        # Guardias require_authenticated, require_admin, require_owner_or_admin
│   │   ├── auth_service.py         # Registro seguro de clientes, login y listado de usuarios
│   │   ├── destination_service.py  # Hito 1: CRUD de destinos y política de retiro lógico
│   │   ├── package_service.py      # Hito 2: Paquetes (>= 2 destinos ordenados) y múltiples salidas
│   │   ├── reservation_service.py  # Hito 3: Reservas multipasajero atómicas y snapshots históricos
│   │   └── trip_progress_service.py# Hito 3: Avance por etapas sincronizado y reporte filtrado
│   │
│   ├── domain/                     # 3. CAPA DE DOMINIO (Entidades POO e Invariantes)
│   │   ├── exceptions.py           # DomainError, AuthenticationError, PermissionDeniedError
│   │   ├── security.py             # Hashing PBKDF2-HMAC-SHA256 con sal aleatoria de 16 bytes
│   │   ├── user.py                 # User (roles estrictos: 'admin' y 'client')
│   │   ├── destination.py          # Destination (validate, retire, reactivate)
│   │   ├── itinerary_stop.py       # ItineraryStop (visit_order, change_order)
│   │   ├── package_departure.py    # PackageDeparture (has_availability, deduct_slots, restore_slots)
│   │   ├── travel_package.py       # TravelPackage (add_stop, calculate_base_price, validate_itinerary)
│   │   ├── passenger.py            # Passenger (update_status)
│   │   ├── trip_progress.py        # TripProgress (record_progress)
│   │   ├── departure_stage.py      # DepartureStage y DepartureStageLog (Asistente de Viajes)
│   │   └── reservation.py          # Reservation (confirm, cancel, snapshots históricos)
│   │
│   └── persistence/                # 4. CAPA DE PERSISTENCIA (Conexión .env y DAOs Parametrizados)
│       ├── connection.py           # Conexión centralizada a SQLite / MySQL desde .env
│       ├── database.py             # Creación de las 8 tablas v2 y carga de datos semilla
│       └── daos/                   # Consultas SQL parametrizadas (? / %s) y transacciones atómicas
│           ├── user_dao.py
│           ├── destination_dao.py
│           ├── package_dao.py
│           ├── reservation_dao.py
│           ├── trip_progress_dao.py
│           └── departure_stage_dao.py
│
└── tests/
    └── test_layers.py              # Suite de 12 pruebas automatizadas cubriendo las 4 capas, 3 hitos y Asistente de Viajes
```

---

## 🚀 Preparación del Entorno

### 1. Requisitos previos e instalación
Requiere **Python 3.10 o superior**. En una terminal ubicada en `Proyecto-Aventura/`:

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

### 2. Configuración del motor de Base de Datos (`.env`)

- **Opción A — SQLite (por defecto, sin servidor externo):**
  ```ini
  DB_ENGINE=sqlite
  DB_NAME=viajes_aventura.db
  ```
- **Opción B — MySQL / MariaDB (XAMPP, WampServer o servidor local):**
  Inicie el servicio MySQL, ejecute [`docs/sql/schema_mysql.sql`](./docs/sql/schema_mysql.sql) (o cree la base `viajes_aventura` vacía para que `main.py` cree automáticamente las 8 tablas) y actualice su `.env`:
  ```ini
  DB_ENGINE=mysql
  DB_HOST=localhost
  DB_PORT=3306
  DB_USER=root
  DB_PASSWORD=
  DB_NAME=viajes_aventura
  ```

---

## 🧪 Ejecución de Pruebas y Demostración del Recorrido Completo

### 1. Suite de Pruebas Automatizadas (Verificación rápida)
```bash
python -m unittest tests/test_layers.py -v
```
Comprueba conexión y creación de las **10 tablas**, hashing `PBKDF2`, validación de entidades POO, permisos RBAC en servicios (`admin`, `assistant`, `client`), CRUD de destinos con retiro lógico, paquetes con ≥ 2 destinos y múltiples salidas, el **Mini Desafío de 3 cupos**, inmutabilidad histórica de reservas, seguimiento secuencial por destino (máx. 1 destino `En curso`, orden estricto, bitácora y cierre del viaje) y reportes filtrados (`Ran 12 tests ... OK`).

### 2. Demostración Interactiva de los 4 Pasos Integrados (Sprint 3)
Inicie la aplicación:
```bash
python main.py
```

#### Cuentas Semilla Preconfiguradas
| Rol | Correo Electrónico | Contraseña | Permisos principales |
| :--- | :--- | :--- | :--- |
| **Administrador** | `admin@aventura.cl` | `Admin1234!` | CRUD de destinos, paquetes y salidas, registro de etapas de viaje, reporte filtrado de pasajeros y listado de usuarios. |
| **Asistente de Viajes** | `asistente@aventura.cl` | `Asistente1234!` | Consulta de paquetes/salidas, registro y asociación de clientes con control de cupos, consulta de pasajeros por salida, avance secuencial de destinos (`Pendiente` → `En curso` → `Finalizado`), bitácora y cierre del viaje. |
| **Cliente (Ana)** | `cliente@aventura.cl` | `Cliente1234!` | Consulta de salidas abiertas, reservas multipasajero, consulta de historial/avance por etapas y cancelación propia. |
| **Cliente (Pedro)** | `pedro@aventura.cl` | `Cliente1234!` | Segunda cuenta cliente lista para demostrar control de cupos (Mini Desafío) y aislamiento de reservas entre clientes. |

#### Recorrido sugerido para la defensa:
1. **Paso 01 — Administrador prepara la oferta:** Inicie sesión con `admin@aventura.cl`, revise `1. Gestión de Destinos` (*Santiago, Mendoza, Buenos Aires*) y en `2. Gestión de Paquetes y Salidas` cree un paquete con ≥ 2 destinos en orden o agregue una nueva salida programada.
2. **Paso 02 — Cliente confirma reserva multipasajero:** Cierre sesión, entre con `cliente@aventura.cl`, elija `1. Consultar Ofertas y Reservar`, seleccione la salida de 3 cupos y reserve para **2 pasajeros** (*Ana Martínez* y *Luis Martínez*). *(Opcional: entre con `pedro@aventura.cl` e intente reservar otros 2 cupos en la misma salida para comprobar el rechazo controlado al quedar solo 1 cupo).*
3. **Paso 03 — Administrador registra avance del viaje:** Inicie con `admin@aventura.cl`, entre a `3. Gestión de Reservas y Registro de Avance por Etapas` → opción `2`, marque la etapa `1. Santiago` como **Completada** y `2. Mendoza` como **En curso**, y compruebe el reporte en `4. Consultar Pasajeros por Paquete, Período y Estado`.
4. **Paso 04 — Persistencia tras reinicio e historial del Cliente:** Cierre completamente el programa (`0. Salir`), vuelva a ejecutar `python main.py`, inicie sesión con `cliente@aventura.cl` y abra `2. Consultar Mis Reservas, Pasajeros y Avance del Viaje` para verificar que el precio contratado, itinerario congelado, pasajeros y etapas continúan intactos.
