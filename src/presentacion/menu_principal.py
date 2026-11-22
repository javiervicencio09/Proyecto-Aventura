"""
Menú Principal y Flujo de Navegación.
Capa de Presentación.

Interactúa exclusivamente a través de los servicios de la Capa de Lógica de Negocio.
No conoce sentencias SQL ni detalles de conexión a la base de datos.
"""
from typing import Optional
from .consola_ui import (
    limpiar_pantalla,
    banner,
    encabezado,
    pausar,
    pedir_texto,
    pedir_password,
    pedir_entero,
    pedir_flotante,
    imprimir_tabla
)
from ..logica_negocio.modelos.usuario import Usuario
from ..logica_negocio.servicios.auth_servicio import AuthServicio
from ..logica_negocio.servicios.destino_servicio import DestinoServicio
from ..logica_negocio.servicios.paquete_servicio import PaqueteServicio
from ..logica_negocio.servicios.reserva_servicio import ReservaServicio
from ..persistencia.conexion import obtener_motor


class AplicacionConsola:
    """Controlador de la interfaz de consola."""

    def __init__(self):
        self.auth_srv = AuthServicio()
        self.destino_srv = DestinoServicio()
        self.paquete_srv = PaqueteServicio()
        self.reserva_srv = ReservaServicio()
        self.usuario_actual: Optional[Usuario] = None

    def ejecutar(self) -> None:
        """Bucle principal de la aplicación."""
        while True:
            limpiar_pantalla()
            banner()
            motor = obtener_motor()
            print(f"[Conexion Activa: Motor '{motor}']")

            if self.usuario_actual:
                print(f"[Sesion iniciada: {self.usuario_actual.full_name} ({self.usuario_actual.role.upper()})]")
                if self.usuario_actual.es_admin:
                    self._menu_administrador()
                else:
                    self._menu_cliente()
            else:
                self._menu_autenticacion()

    # --------------------------------------------------------------------------
    # Menú de Autenticación / Registro
    # --------------------------------------------------------------------------
    def _menu_autenticacion(self) -> None:
        encabezado("Acceso al Sistema")
        print("1. Iniciar Sesion")
        print("2. Registrar Nueva Cuenta de Cliente")
        print("3. Ver Catalogo Publico de Paquetes")
        print("0. Salir")
        print("-" * 65)

        opc = pedir_texto("Seleccione una opcion")
        if opc == "1":
            self._login()
        elif opc == "2":
            self._registro()
        elif opc == "3":
            self._catalogo_publico()
        elif opc == "0":
            print("\n¡Gracias por utilizar el sistema Viajes Aventura!")
            exit(0)
        else:
            print("  [!] Opcion invalida.")
            pausar()

    def _login(self) -> None:
        encabezado("Inicio de Sesion Seguro")
        email = pedir_texto("Correo electronico")
        password = pedir_password("Contraseña")

        usuario = self.auth_srv.autenticar(email, password)
        if usuario:
            self.usuario_actual = usuario
            print(f"\n  [OK] ¡Bienvenido(a), {usuario.full_name}!")
        else:
            print("\n  [ERROR] Credenciales incorrectas o usuario no encontrado.")
        pausar()

    def _registro(self) -> None:
        encabezado("Registro de Nuevo Cliente")
        nombre = pedir_texto("Nombre completo")
        email = pedir_texto("Correo electronico")
        print("  (La contraseña debe tener min. 8 caracteres, mayuscula, minuscula y numero)")
        password = pedir_password("Contraseña nueva")

        try:
            nuevo = self.auth_srv.registrar_usuario(nombre, email, password, role="cliente")
            print(f"\n  [OK] Registro exitoso para '{nuevo.full_name}'. Ya puede iniciar sesion.")
        except Exception as e:
            print(f"\n  [ERROR] No se pudo registrar: {e}")
        pausar()

    def _catalogo_publico(self) -> None:
        encabezado("Catalogo de Paquetes Disponibles")
        paquetes = self.paquete_srv.listar_paquetes(solo_con_cupos=True)
        cols = ["ID", "Nombre", "Inicio", "Termino", "Costo ($CLP)", "Cupos"]
        filas = [
            [p.id, p.name, p.start_date, p.end_date, f"${p.total_cost:,.0f}", p.available_slots]
            for p in paquetes
        ]
        imprimir_tabla(cols, filas)
        pausar()

    # --------------------------------------------------------------------------
    # Menú para Clientes
    # --------------------------------------------------------------------------
    def _menu_cliente(self) -> None:
        encabezado("Panel de Cliente")
        print("1. Ver Paquetes Turisticos y Reservar")
        print("2. Ver Mi Historial de Reservas")
        print("3. Cancelar una Reserva")
        print("9. Cerrar Sesion")
        print("-" * 65)

        opc = pedir_texto("Seleccione una opcion")
        if opc == "1":
            self._cliente_reservar()
        elif opc == "2":
            self._cliente_historial()
        elif opc == "3":
            self._cliente_cancelar()
        elif opc == "9":
            self.usuario_actual = None
            print("\n  [OK] Sesion cerrada correctamente.")
            pausar()
        else:
            print("  [!] Opcion invalida.")
            pausar()

    def _cliente_reservar(self) -> None:
        encabezado("Reservar Paquete Turistico")
        paquetes = self.paquete_srv.listar_paquetes(solo_con_cupos=True)
        cols = ["ID", "Nombre", "Inicio", "Termino", "Costo ($CLP)", "Cupos"]
        filas = [
            [p.id, p.name, p.start_date, p.end_date, f"${p.total_cost:,.0f}", p.available_slots]
            for p in paquetes
        ]
        imprimir_tabla(cols, filas)

        if not paquetes:
            pausar()
            return

        paquete_id = pedir_entero("Ingrese ID del paquete a reservar (0 para volver)", min_val=0)
        if paquete_id == 0:
            return

        # Detalle del paquete
        detalle = self.paquete_srv.obtener_detalle(paquete_id)
        if not detalle:
            print("  [ERROR] Paquete no encontrado.")
            pausar()
            return

        print(f"\nPaquete seleccionado: {detalle.name}")
        print(f"Costo a pagar: ${detalle.total_cost:,.0f} CLP")
        if detalle.destinos:
            print("Destinos incluidos:")
            for d in detalle.destinos:
                print(f" - {d.name}")

        confirmar = pedir_texto("¿Confirma la reserva? (s/n)").lower()
        if confirmar == "s":
            try:
                res = self.reserva_srv.realizar_reserva(self.usuario_actual.id, paquete_id)
                print(f"\n  [OK] ¡Reserva #{res.id} confirmada exitosamente!")
            except Exception as e:
                print(f"\n  [ERROR] {e}")
        else:
            print("  Operacion cancelada.")
        pausar()

    def _cliente_historial(self) -> None:
        encabezado("Mi Historial de Reservas")
        reservas = self.reserva_srv.listar_reservas_usuario(self.usuario_actual.id)
        cols = ["ID Reserva", "Paquete", "Fecha Registro", "Estado", "Monto"]
        filas = [
            [r.id, r.paquete_nombre, r.reservation_date, r.status.upper(), f"${r.total_paid:,.0f}"]
            for r in reservas
        ]
        imprimir_tabla(cols, filas)
        pausar()

    def _cliente_cancelar(self) -> None:
        encabezado("Cancelar Reserva")
        reservas = self.reserva_srv.listar_reservas_usuario(self.usuario_actual.id)
        activas = [r for r in reservas if r.status == "confirmada"]
        cols = ["ID Reserva", "Paquete", "Fecha Registro", "Monto"]
        filas = [
            [r.id, r.paquete_nombre, r.reservation_date, f"${r.total_paid:,.0f}"]
            for r in activas
        ]
        imprimir_tabla(cols, filas)

        if not activas:
            print("  No posee reservas activas para cancelar.")
            pausar()
            return

        reserva_id = pedir_entero("Ingrese ID de la reserva a cancelar (0 para volver)", min_val=0)
        if reserva_id == 0:
            return

        # Verificar que la reserva pertenezca al usuario
        if not any(r.id == reserva_id for r in activas):
            print("  [ERROR] Reserva no encontrada en sus reservas activas.")
            pausar()
            return

        confirma = pedir_texto("¿Seguro que desea cancelar la reserva? (s/n)").lower()
        if confirma == "s":
            try:
                self.reserva_srv.cancelar_reserva(reserva_id)
                print(f"\n  [OK] Reserva #{reserva_id} cancelada y cupo restablecido.")
            except Exception as e:
                print(f"\n  [ERROR] {e}")
        pausar()

    # --------------------------------------------------------------------------
    # Menú para Administradores
    # --------------------------------------------------------------------------
    def _menu_administrador(self) -> None:
        encabezado("Panel Administrativo")
        print("1. Gestion de Destinos Turisticos")
        print("2. Gestion de Paquetes Turisticos")
        print("3. Ver Todas las Reservas del Sistema")
        print("4. Ver Usuarios Registrados")
        print("9. Cerrar Sesion")
        print("-" * 65)

        opc = pedir_texto("Seleccione una opcion")
        if opc == "1":
            self._admin_destinos()
        elif opc == "2":
            self._admin_paquetes()
        elif opc == "3":
            self._admin_reservas()
        elif opc == "4":
            self._admin_usuarios()
        elif opc == "9":
            self.usuario_actual = None
            print("\n  [OK] Sesion cerrada correctamente.")
            pausar()
        else:
            print("  [!] Opcion invalida.")
            pausar()

    def _admin_destinos(self) -> None:
        while True:
            limpiar_pantalla()
            encabezado("Gestion de Destinos Turisticos")
            destinos = self.destino_srv.listar_destinos(solo_activos=False)
            cols = ["ID", "Nombre", "Costo Base", "Estado"]
            filas = [
                [d.id, d.name, f"${d.base_cost:,.0f}", "ACTIVO" if d.activo else "INACTIVO"]
                for d in destinos
            ]
            imprimir_tabla(cols, filas)

            print("\n1. Registrar Nuevo Destino")
            print("2. Desactivar Destino Existente")
            print("0. Volver")
            sub_opc = pedir_texto("Seleccione")
            if sub_opc == "1":
                nom = pedir_texto("Nombre del destino")
                costo = pedir_flotante("Costo base ($CLP)")
                try:
                    d_nuevo = self.destino_srv.registrar_destino(nom, costo)
                    print(f"\n  [OK] Destino #{d_nuevo.id} creado.")
                except Exception as e:
                    print(f"\n  [ERROR] {e}")
                pausar()
            elif sub_opc == "2":
                d_id = pedir_entero("ID del destino a desactivar", min_val=1)
                self.destino_srv.desactivar_destino(d_id)
                print(f"\n  [OK] Destino #{d_id} desactivado.")
                pausar()
            elif sub_opc == "0":
                break

    def _admin_paquetes(self) -> None:
        while True:
            limpiar_pantalla()
            encabezado("Gestion de Paquetes Turisticos")
            paquetes = self.paquete_srv.listar_paquetes(solo_con_cupos=False)
            cols = ["ID", "Nombre", "Inicio", "Termino", "Costo ($CLP)", "Cupos"]
            filas = [
                [p.id, p.name, p.start_date, p.end_date, f"${p.total_cost:,.0f}", p.available_slots]
                for p in paquetes
            ]
            imprimir_tabla(cols, filas)

            print("\n1. Crear Nuevo Paquete con Destinos")
            print("0. Volver")
            sub_opc = pedir_texto("Seleccione")
            if sub_opc == "1":
                nom = pedir_texto("Nombre del paquete")
                inicio = pedir_texto("Fecha inicio (AAAA-MM-DD)")
                termino = pedir_texto("Fecha termino (AAAA-MM-DD)")
                cupos = pedir_entero("Cupos disponibles", min_val=1)

                destinos_activos = self.destino_srv.listar_destinos(solo_activos=True)
                print("\nDestinos activos disponibles:")
                for d in destinos_activos:
                    print(f"  [{d.id}] {d.name} (${d.base_cost:,.0f})")

                dest_ids_str = pedir_texto("Ingrese IDs de destinos separados por coma (ej: 1, 3)")
                try:
                    dest_ids = [int(x.strip()) for x in dest_ids_str.split(",") if x.strip()]
                    costo_sug = self.paquete_srv.calcular_costo_base_destinos(dest_ids)
                    print(f"\nCosto base acumulado de destinos: ${costo_sug:,.0f}")
                    costo_final = pedir_flotante(f"Costo total del paquete (deje 0 para usar ${costo_sug:,.0f})", min_val=0)
                    costo_a_usar = costo_final if costo_final > 0 else costo_sug

                    p_nuevo = self.paquete_srv.crear_paquete(
                        name=nom,
                        start_date=inicio,
                        end_date=termino,
                        destination_ids=dest_ids,
                        total_cost=costo_a_usar,
                        available_slots=cupos
                    )
                    print(f"\n  [OK] ¡Paquete #{p_nuevo.id} '{p_nuevo.name}' creado exitosamente!")
                except Exception as e:
                    print(f"\n  [ERROR] {e}")
                pausar()
            elif sub_opc == "0":
                break

    def _admin_reservas(self) -> None:
        encabezado("Todas las Reservas del Sistema")
        reservas = self.reserva_srv.listar_todas()
        cols = ["ID", "Cliente", "Email", "Paquete", "Fecha", "Estado", "Total"]
        filas = [
            [r.id, r.usuario_nombre, r.status, r.paquete_nombre, r.reservation_date, r.status.upper(), f"${r.total_paid:,.0f}"]
            for r in reservas
        ]
        imprimir_tabla(cols, filas)
        pausar()

    def _admin_usuarios(self) -> None:
        encabezado("Usuarios Registrados en el Sistema")
        from ..persistencia.daos.usuario_dao import UsuarioDAO
        usuarios = UsuarioDAO.listar_todos()
        cols = ["ID", "Nombre Completo", "Email", "Rol", "Fecha Creacion"]
        filas = [
            [u["id"], u["full_name"], u["email"], u["role"].upper(), u["created_at"]]
            for u in usuarios
        ]
        imprimir_tabla(cols, filas)
        pausar()


def iniciar_aplicacion() -> None:
    """Función de arranque de la interfaz de usuario."""
    app = AplicacionConsola()
    app.ejecutar()

