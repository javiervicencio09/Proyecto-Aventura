# Proyecto Aventura — Sistema de Gestión de Viajes Turísticos

Base inicial de software para la agencia de viajes **"Viajes Aventura"**, desarrollada bajo una **arquitectura por capas** con buenas prácticas de programación orientada a objetos segura, persistencia desacoplada y gestión estricta de variables de entorno.

---

## 🏛️ Arquitectura por Capas

El proyecto está diseñado siguiendo una separación rigurosa de responsabilidades en tres capas fundamentales:

```
Proyecto-Aventura/
│
├── .env.example              # Plantilla de variables de entorno (versionado en Git)
├── .env                      # Variables de entorno reales (LOCAL ÚNICAMENTE - en .gitignore)
├── .gitignore                # Reglas de exclusión de Git (ignora .env, *.db, caches, etc.)
├── requirements.txt          # Dependencias del proyecto (python-dotenv, PyMySQL)
├── README.md                 # Documentación del proyecto, preparación y pruebas
├── main.py                   # Punto de entrada de la aplicación
│
├── docs/                     # DOCUMENTACIÓN Y ESPECIFICACIONES
│   ├── requerimientos.md     # Matriz formal de Requerimientos Funcionales y No Funcionales
│   ├── validacion_bd.md      # Modelo físico v2, 10 preguntas de validación y auditoría IA
│   ├── plantilla BDD.jpg     # Borrador inicial ERD (v1)
│   ├── modelo_fisico_v2.drawio # Diagrama editable del Modelo Físico v2
│   └── sql/                  # Scripts DDL v2 y datos de ejemplo para SQLite y MySQL
│       ├── schema_sqlite.sql
│       ├── schema_mysql.sql
│       └── datos_ejemplo_v2.sql
│
├── src/
│   ├── presentacion/         # 1. CAPA DE PRESENTACIÓN (UI / Consola)
│   │   ├── __init__.py
│   │   ├── consola_ui.py     # Componentes visuales, tablas, inputs seguros y formateo
│   │   └── menu_principal.py # Orquestación de menús (Cliente / Administrador / Público)
│   │
│   ├── logica_negocio/       # 2. CAPA DE LÓGICA DE NEGOCIO (Dominio y Reglas)
│   │   ├── __init__.py
│   │   ├── seguridad.py      # Hashing PBKDF2-HMAC-SHA256, validación de contraseñas y correos
│   │   ├── modelos/          # Entidades POO del dominio (Usuario, Destino, Paquete, Reserva)
│   │   └── servicios/        # Lógica de negocio (AuthServicio, DestinoServicio, PaqueteServicio, ReservaServicio)
│   │
│   └── persistencia/         # 3. CAPA DE PERSISTENCIA (Base de Datos y DAOs)
│       ├── __init__.py
│       ├── conexion.py       # Conexión centralizada a BD (SQLite / MySQL) usando variables de entorno
│       ├── base_datos.py     # Creación de tablas (DDL) y carga de datos semilla iniciales
│       └── daos/             # Data Access Objects con consultas SQL parametrizadas (anti SQL Injection)
│           ├── usuario_dao.py
│           ├── destino_dao.py
│           ├── paquete_dao.py
│           └── reserva_dao.py
│
└── tests/                    # PRUEBAS AUTOMATIZADAS
    ├── __init__.py
    └── test_capas.py         # Suite de pruebas unitarias e integrales para las 3 capas
```

### Detalle de las Capas:

1. **Capa de Presentación (`src/presentacion/`)**:
   - Encargada de la interacción directa con el usuario mediante interfaz de consola estructurada (CLI).
   - Captura datos, valida tipos primitivos de entrada y renderiza menús y tablas informativas.
   - **Regla estricta:** No ejecuta sentencias SQL ni conoce la base de datos; delega todas las operaciones a la capa de lógica de negocio.

2. **Capa de Lógica de Negocio (`src/logica_negocio/`)**:
   - Contiene las reglas operativas de la agencia:
     - Validación de credenciales y seguridad de contraseñas con hashing criptográfico (`PBKDF2-HMAC-SHA256` con sal aleatoria de 16 bytes).
     - Validación de consistencia de fechas (inicio < término), cálculo de costos de paquetes y disponibilidad de cupos.
     - Gestión transaccional de reservas: decremento atómico de cupos al reservar y restitución de cupo al cancelar.
   - **Regla estricta:** Es independiente del conector o motor de base de datos específico; delega la persistencia a los DAOs.

3. **Capa de Persistencia (`src/persistencia/`)**:
   - **Aquí reside la conexión a la base de datos (`conexion.py`)**.
   - Soporta de forma transparente **SQLite** (por defecto, sin configuración adicional requerida) y **MySQL** (mediante PyMySQL).
   - Implementa el patrón **DAO (Data Access Object)** con consultas preparadas y parametrizadas (`?` para SQLite o `%s` para MySQL) para evitar vulnerabilidades de inyección SQL.

---

## 🔐 Política de Variables de Entorno y Git

- **`.env.example` (Versionado en Git)**: Contiene la plantilla de configuración documentada con valores de ejemplo seguros y explicaciones para cada parámetro. Debe mantenerse actualizado al añadir nuevas variables.
- **`.env` (Exclusivo en Local)**: Contiene los valores de configuración reales del entorno local (claves, rutas de base de datos o contraseñas). **Está explícitamente ignorado en `.gitignore`** y nunca debe ser commiteado al repositorio.
- **`.gitignore` (Versionado en Git)**: Configurado para excluir:
  - Archivos `.env` y variantes locales.
  - Bases de datos locales (`*.db`, `*.sqlite`, `*.sqlite3`).
  - Entornos virtuales (`.venv/`, `venv/`).
  - Archivos temporales y caché de Python (`__pycache__/`, `*.pyc`).

---

## 🚀 Preparación del Entorno

Siga los siguientes pasos para configurar y ejecutar el proyecto desde cero:

### 1. Requisitos Previos
- **Python 3.10 o superior** instalado en el sistema.
- Verificar versión en terminal:
  ```bash
  python --version
  ```

### 2. (Opcional pero Recomendado) Crear y Activar un Entorno Virtual

En Windows (PowerShell o CMD):
```powershell
python -m venv .venv
.venv\Scripts\activate
```

En Linux / macOS:
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Instalar Dependencias del Proyecto
Instale los paquetes requeridos indicados en `requirements.txt`:
```bash
pip install -r requirements.txt
```

### 4. Configurar el Archivo de Entorno `.env`
Genere su archivo local a partir de la plantilla versionada:

En Windows (CMD / PowerShell):
```powershell
copy .env.example .env
```

En Linux / macOS:
```bash
cp .env.example .env
```

#### Opciones de Base de Datos en `.env`:

* **Opción A: SQLite (Recomendada para pruebas rápidas out-of-the-box)**:
  No requiere instalar ningún servidor adicional. Mantenga en su `.env`:
  ```ini
  DB_ENGINE=sqlite
  DB_NAME=viajes_aventura.db
  ```

* **Opción B: MySQL (XAMPP / WampServer / Servidor Remoto)**:
  Si prefiere usar MySQL, puede crear la base de datos ejecutando el script `docs/sql/schema_mysql.sql` (o dejar que `main.py` cree las tablas automáticamente tras crear la BD `viajes_aventura`) y configure su `.env`:
  ```ini
  DB_ENGINE=mysql
  DB_HOST=localhost
  DB_PORT=3306
  DB_USER=root
  DB_PASSWORD=
  DB_NAME=viajes_aventura
  ```

---

## 🧪 Cómo Hacer la Prueba

El proyecto incluye dos métodos de prueba: una **suite de pruebas automatizadas** y una **prueba interactiva en consola**.

### Método 1: Prueba Automatizada (Recomendado para verificación rápida)

Ejecute la suite completa de pruebas unitarias e integrales que valida las tres capas:
```bash
python -m unittest tests/test_capas.py -v
```

**Lo que verifica esta prueba:**
1. **Capa de Persistencia:** Apertura/cierre de conexión a la BD, creación automática de las 5 tablas relacionales y operaciones CRUD parametrizadas.
2. **Capa de Lógica de Negocio:** Hashing PBKDF2 y comparación resistente a timing attacks, validación de modelos POO (fechas, correos, costos positivos), registro de usuarios, creación de paquetes turísticos y reservas con ajuste atómico de cupos.
3. **Capa de Presentación:** Inicialización correcta de controladores e inyección de servicios.

Resultado esperado:
```text
test_01_persistencia_conexion_exitosa ... ok
test_02_persistencia_tablas_creadas ... ok
test_03_persistencia_daos_crud ... ok
test_04_negocio_seguridad_hashing ... ok
test_05_negocio_validacion_modelos_poo ... ok
test_06_negocio_servicios_flujo_completo ... ok
test_07_negocio_crud_destinos_completo ... ok
test_08_presentacion_inicializacion_controlador ... ok

Ran 8 tests in 0.671s
OK
```

---

### Método 2: Prueba Manual Interactiva

Inicie la aplicación principal:
```bash
python main.py
```

Al iniciar, el sistema verificará automáticamente la base de datos y cargará los **datos semilla de prueba** si la base está vacía.

#### Cuentas de Acceso Preconfiguradas:

| Rol | Correo Electrónico | Contraseña | Capacidades |
| :--- | :--- | :--- | :--- |
| **Administrador** | `admin@aventura.cl` | `Admin1234!` | Gestión de destinos, creación de paquetes, visualización de todas las reservas y usuarios. |
| **Cliente** | `cliente@aventura.cl` | `Cliente1234!` | Ver catálogo, realizar reservas de paquetes turísticos, revisar historial propio y cancelar reservas. |

#### Casos de Prueba Sugeridos:
1. **Acceso Público:** Seleccione la opción `3` en el menú inicial para ver el catálogo público de paquetes sin iniciar sesión.
2. **Registro de Usuario:** Seleccione la opción `2` para registrar un nuevo cliente con correo y contraseña propia (debe cumplir los requisitos de seguridad).
3. **Flujo de Cliente:** Inicie sesión con `cliente@aventura.cl` (o el usuario recién creado), seleccione `1. Ver Paquetes Turisticos y Reservar` y confirme una reserva. Luego revise `2. Ver Mi Historial de Reservas`.
4. **Flujo de Administrador (CRUD Completo de Destinos):** Cierre sesión, inicie con `admin@aventura.cl` e ingrese a `1. Gestion de Destinos Turisticos` para:
   - Registrar un nuevo destino con nombre, descripción y costo base.
   - Consultar detalle por ID o buscar destinos por texto.
   - Modificar nombre, descripción o costo de un destino existente.
   - Retirar o reactivar un destino conservando el historial de viajes, o eliminar físicamente si no tiene paquetes asociados.
   - También puede ingresar a `2. Gestion de Paquetes Turisticos` para combinar destinos en un paquete con cupos definidos.
