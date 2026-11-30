# Especificación de Requerimientos de Software (ERS) — Viajes Aventura

Este documento consolida la matriz formal de **Requerimientos Funcionales (RF)** y **Requerimientos No Funcionales (RNF)** del sistema "Viajes Aventura", correspondiente a la Unidad 4 (Unidad Integradora: POO Seguro - TI3021).

---

## 1. Requerimientos Funcionales (RF)

### Módulo 1: Gestión de destinos
| ID | Descripción | Prioridad | Criterio de aceptación (Comprobación) |
| :--- | :--- | :--- | :--- |
| **RF-01** | El sistema debe permitir registrar nuevos destinos turísticos. | Alta | Al ingresar los datos obligatorios de un destino válido y confirmar, el registro se guarda en la base de datos y aparece en el listado general. |
| **RF-02** | El sistema debe permitir modificar la información de destinos existentes. | Alta | Al actualizar uno o más campos de un destino registrado, los cambios persisten en la base de datos y se visualizan al consultar nuevamente el destino. |
| **RF-03** | El sistema debe permitir eliminar destinos existentes. | Media | Al eliminar un destino, este deja de mostrarse en el listado de destinos disponibles (o se bloquea su eliminación con un mensaje claro si está asociado a un paquete activo). |
| **RF-04** | El sistema debe permitir listar todos los destinos disponibles. | Alta | Al consultar el listado, el sistema muestra todos los destinos activos registrados con su información principal (nombre, descripción y costo base). |

### Módulo 2: Gestión de paquetes turísticos
| ID | Descripción | Prioridad | Criterio de aceptación (Comprobación) |
| :--- | :--- | :--- | :--- |
| **RF-05** | El sistema debe permitir crear paquetes turísticos combinando múltiples destinos en un orden de visita. | Alta | Al crear un paquete seleccionando dos o más destinos registrados y su orden de parada, el paquete queda almacenado con el itinerario ordenado correctamente. |
| **RF-06** | El sistema debe permitir definir salidas con fechas, precios y cupos independientes para cada paquete turístico. | Alta | El mismo paquete puede ofrecerse en distintas fechas (`package_departures`), conservando cada salida su fecha de inicio, término (posterior a la de inicio), precio y cupos independientes. |
| **RF-07** | El sistema debe calcular automáticamente el costo base del paquete en base a los destinos seleccionados. | Alta | Al seleccionar o modificar los destinos incluidos en un paquete, el monto calculado coincide exactamente con la suma de los costos de los destinos seleccionados. |
| **RF-08** | El sistema debe permitir consultar la disponibilidad de las salidas de paquetes turísticos. | Alta | Al consultar un paquete o salida, el sistema indica si cuenta con disponibilidad vigente según sus fechas, estado y cupos restantes. |

### Módulo 3: Gestión de reservas y seguimiento de viaje
| ID | Descripción | Prioridad | Criterio de aceptación (Comprobación) |
| :--- | :--- | :--- | :--- |
| **RF-09** | El sistema debe permitir a los usuarios registrarse con sus datos y credenciales de acceso. | Alta | Al completar el registro con datos válidos y un correo/usuario único, la cuenta queda creada en la base de datos y habilitada para iniciar sesión. |
| **RF-10** | El sistema debe permitir a los usuarios registrados autenticarse para acceder al sistema. | Alta | Al ingresar credenciales válidas, el usuario accede a su sesión; ante credenciales incorrectas, el acceso es denegado con un mensaje de error en español. |
| **RF-11** | El sistema debe permitir a los usuarios autenticados realizar reservas para uno o varios pasajeros en salidas disponibles. | Alta | Al confirmar la reserva indicando los pasajeros y verificando cupos suficientes (`available_slots >= N`), el sistema registra la reserva, sus pasajeros y descuenta los `N` cupos. |
| **RF-12** | El sistema debe almacenar reservas, precios e itinerarios contratados de forma persistente e inmutable. | Alta | Al cerrar y volver a abrir la aplicación, las reservas continúan almacenadas y conservan el precio e itinerario histórico contratado aunque el paquete o sus destinos cambien posteriormente. |
| **RF-13** | El sistema debe permitir consultar el historial de reservas y registrar/consultar el avance por etapas del viaje. | Media | El cliente visualiza sus reservas, pasajeros y progreso; el administrador/operador registra el avance de etapas por pasajero y consulta pasajeros por paquete, período y estado. |

### Módulo 4: Gestión de sistema
| ID | Descripción | Prioridad | Criterio de aceptación (Comprobación) |
| :--- | :--- | :--- | :--- |
| **RF-14** | El sistema debe validar todos los datos ingresados por el usuario antes de procesarlos o guardarlos. | Alta | Ante campos vacíos, formatos inválidos (correos, fechas o valores negativos) o rangos incoherentes, el sistema rechaza la entrada y muestra un mensaje claro sin caer en errores no controlados. |

---

## 2. Requerimientos No Funcionales (RNF)

| ID | Categoría | Descripción | Prioridad | Criterio de aceptación (Comprobación) |
| :--- | :--- | :--- | :--- | :--- |
| **RNF-01** | Seguridad (Credenciales) | El sistema debe proteger las credenciales y datos sensibles almacenando las contraseñas mediante algoritmos de hashing seguro de librerías oficiales de Python. | Alta | Al inspeccionar directamente la tabla de usuarios en la base de datos, el campo de contraseña contiene únicamente un hash y nunca la clave en texto plano. |
| **RNF-02** | Seguridad (Autenticación) | El acceso a las operaciones protegidas debe validar rigurosamente la autenticación del usuario mediante librerías oficiales. | Alta | Ningún usuario sin sesión autenticada puede registrar reservas, consultar historiales ajenos ni ejecutar operaciones administrativas. |
| **RNF-03** | Persistencia | La solución debe implementar persistencia en base de datos relacional en Python (iniciando con SQLite en el Hito 1 y pasando a MySQL en el Hito 2). | Alta | La prueba de conexión a SQLite se ejecuta de forma repetible siguiendo los pasos del README sin errores. |
| **RNF-04** | Arquitectura y POO | El sistema debe desarrollarse en Python aplicando Programación Orientada a Objetos, coherencia con el diagrama UML y separación por capas (presentación, lógica de negocio y persistencia). | Alta | La conexión y consultas a la base de datos residen exclusivamente en la capa de persistencia, separadas de la lógica de negocio y la presentación. |
| **RNF-05** | Configuración segura | Las variables de entorno sensibles deben manejarse de forma local en un archivo .env excluido del repositorio mediante .gitignore, versionando solo .env.example. | Alta | El repositorio en GitHub contiene .gitignore y .env.example, y no expone ningún archivo .env real ni credenciales en el historial de commits. |
| **RNF-06** | Estándar de código | El código fuente (Python y SQL) debe redactarse en inglés, mientras que todos los mensajes mostrados al usuario deben estar en español. | Media | Clases, métodos, variables, tablas y columnas están nombrados en inglés; menús, alertas y confirmaciones al usuario se muestran en español. |

---

## 3. Modelo Entidad-Relación (BDD)

Diagrama de la estructura y relaciones de las tablas de la base de datos:

![Plantilla BDD](./plantilla%20BDD.jpg)


