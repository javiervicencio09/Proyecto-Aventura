import sys
from typing import Dict, List, Optional
from ..domain.reservation import Reservation
from ..domain.user import User
from ..services.auth_service import AuthService
from ..services.destination_service import DestinationService
from ..services.package_service import PackageService
from ..services.reservation_service import ReservationService
from ..services.trip_progress_service import TripProgressService
from .console_ui import (
    clear_screen,
    pause,
    print_banner,
    print_header,
    print_table,
    prompt_float,
    prompt_float_default,
    prompt_int,
    prompt_optional_int,
    prompt_password,
    prompt_text,
    prompt_text_default,
    truncate_text,
)

class ConsoleApplication:
    """Main CLI controller orchestrating Administrator, Client, and Public flows."""

    def __init__(
        self,
        auth_service: Optional[AuthService] = None,
        destination_service: Optional[DestinationService] = None,
        package_service: Optional[PackageService] = None,
        reservation_service: Optional[ReservationService] = None,
        trip_progress_service: Optional[TripProgressService] = None,
    ) -> None:
        self.auth_service = auth_service or AuthService()
        self.destination_service = destination_service or DestinationService()
        self.package_service = package_service or PackageService()
        self.reservation_service = reservation_service or ReservationService()
        self.trip_progress_service = trip_progress_service or TripProgressService()
        self.current_user: Optional[User] = None

    def run(self) -> None:
        while True:
            clear_screen()
            print_banner()
            engine = self.auth_service.get_active_database_engine()
            print(f"  [Motor de Base de Datos Activo: '{engine}']")

            if self.current_user:
                print(
                    f"  [Sesión Activa: {self.current_user.full_name} "
                    f"<{self.current_user.email}> | Rol: {self.current_user.role_label}]"
                )
                if self.current_user.is_admin():
                    self._show_admin_menu()
                elif self.current_user.is_assistant():
                    self._show_assistant_menu()
                else:
                    self._show_client_menu()
            else:
                self._show_public_menu()

    def _show_public_menu(self) -> None:
        print_header("Acceso al Sistema Viajes Aventura")
        print("1. Iniciar Sesión")
        print("2. Registrar Nueva Cuenta de Cliente")
        print("3. Ver Catálogo Público de Ofertas y Salidas Disponibles")
        print("0. Salir")
        print("-" * 78)

        option = prompt_text("Seleccione una opción")
        if option == "1":
            self._handle_login()
        elif option == "2":
            self._handle_client_registration()
        elif option == "3":
            self._show_public_catalog()
        elif option == "0":
            print("\n¡Gracias por utilizar el sistema Viajes Aventura!")
            sys.exit(0)
        else:
            print("\n  [!] Opción inválida. Intente nuevamente.")
            pause()

    def _handle_login(self) -> None:
        print_header("Inicio de Sesión Seguro")
        email = prompt_text("Correo electrónico")
        password = prompt_password("Contraseña")

        user = self.auth_service.authenticate(email, password)
        if user:
            self.current_user = user
            print(f"\n  [OK] ¡Bienvenido(a), {user.full_name} ({user.role_label})!")
        else:
            print("\n  [ERROR] Credenciales incorrectas o usuario no registrado.")
        pause()

    def _handle_client_registration(self) -> None:
        print_header("Registro de Nuevo Cliente")
        full_name = prompt_text("Nombre completo")
        email = prompt_text("Correo electrónico")
        print("  (Requisitos: mín. 8 caracteres, mayúscula, minúscula y número o símbolo)")
        password = prompt_password("Contraseña nueva")

        try:
            created = self.auth_service.register_client(full_name, email, password)
            print(f"\n  [OK] Cuenta registrada para '{created.full_name}'. Ya puede iniciar sesión.")
        except Exception as exc:
            print(f"\n  [ERROR] No se pudo completar el registro: {exc}")
        pause()

    def _show_public_catalog(self) -> None:
        print_header("Catálogo Público de Salidas Programadas Disponibles")
        departures = self.package_service.list_available_departures()
        cols = ["ID Salida", "Paquete", "Itinerario (Orden)", "Inicio", "Término", "Precio p/p", "Cupos"]
        rows = [
            [
                dep.id,
                truncate_text(dep.package_name, 26),
                truncate_text(dep.itinerary_summary, 32),
                dep.start_date,
                dep.end_date,
                f"${dep.price:,.0f}",
                f"{dep.available_slots}/{dep.total_slots}",
            ]
            for dep in departures
        ]
        print_table(cols, rows)
        pause()

    def _show_client_menu(self) -> None:
        print_header("Panel de Cliente")
        print("1. Consultar Ofertas y Reservar para Uno o Varios Pasajeros")
        print("2. Consultar Mis Reservas, Pasajeros y Avance del Viaje")
        print("3. Cancelar una Reserva Activa")
        print("9. Cerrar Sesión")
        print("-" * 78)

        option = prompt_text("Seleccione una opción")
        if option == "1":
            self._client_create_reservation()
        elif option == "2":
            self._client_view_history_and_progress()
        elif option == "3":
            self._client_cancel_reservation()
        elif option == "9":
            self.current_user = None
            print("\n  [OK] Sesión cerrada correctamente.")
            pause()
        else:
            print("\n  [!] Opción inválida. Seleccione una opción del menú.")
            pause()

    def _client_create_reservation(self) -> None:
        assert self.current_user is not None
        print_header("Reservar Salida Programada")
        departures = self.package_service.list_available_departures()
        cols = ["ID Salida", "Paquete", "Itinerario (Orden)", "Inicio", "Término", "Precio p/p", "Cupos Disp."]
        rows = [
            [
                dep.id,
                truncate_text(dep.package_name, 24),
                truncate_text(dep.itinerary_summary, 30),
                dep.start_date,
                dep.end_date,
                f"${dep.price:,.0f}",
                f"{dep.available_slots}/{dep.total_slots}",
            ]
            for dep in departures
        ]
        print_table(cols, rows)

        if not departures:
            pause()
            return

        departure_id = prompt_int("Ingrese el ID de la Salida que desea reservar (0 para volver)", min_val=0)
        if departure_id == 0:
            return

        departure = self.package_service.get_departure_detail(departure_id)
        if not departure:
            print(f"\n  [ERROR] No existe una salida programada con ID {departure_id}.")
            pause()
            return

        print(f"\n  Paquete seleccionado : {departure.package_name}")
        print(f"  Recorrido en orden   : {departure.itinerary_summary}")
        print(f"  Fechas de viaje      : {departure.start_date} al {departure.end_date}")
        print(f"  Precio por pasajero  : ${departure.price:,.0f} CLP")
        print(f"  Cupos disponibles    : {departure.available_slots} de {departure.total_slots}")

        pax_count = prompt_int("\n¿Para cuántos pasajeros desea reservar? (0 para cancelar)", min_val=0)
        if pax_count == 0:
            return

        passengers_payload: List[Dict[str, str]] = []
        print("\nIngrese los datos de cada pasajero:")
        for idx in range(1, pax_count + 1):
            print(f"\n  --- Pasajero #{idx} ---")
            if idx == 1:
                p_name = prompt_text_default("  Nombre completo", self.current_user.full_name)
            else:
                p_name = prompt_text("  Nombre completo")
            p_doc = prompt_text("  Documento (RUT o Pasaporte)")
            passengers_payload.append({"full_name": p_name, "document_id": p_doc})

        estimated_total = departure.price * pax_count
        print(f"\n  Resumen: {pax_count} pasajero(s) x ${departure.price:,.0f} = Total ${estimated_total:,.0f} CLP")
        confirm = prompt_text("¿Confirma la reserva? (s/n)").lower()
        if confirm != "s":
            print("  Operación cancelada por el usuario.")
            pause()
            return

        try:
            reservation = self.reservation_service.create_reservation(
                actor=self.current_user,
                departure_id=departure_id,
                passengers_data=passengers_payload,
            )
            print(
                f"\n  [OK] ¡Reserva #{reservation.id} confirmada exitosamente para "
                f"{reservation.passenger_count} pasajero(s)!"
            )
            print(f"  Itinerario contratado: {reservation.itinerary_snapshot}")
        except Exception as exc:
            print(f"\n  [ERROR] No se pudo confirmar la reserva: {exc}")
        pause()

    def _render_reservation_detail(self, detail: Reservation) -> None:
        print(f"\n  Reserva #            : {detail.id} ({detail.status_label})")
        print(f"  Titular              : {detail.user_name} <{detail.user_email}>")
        print(f"  Paquete              : {detail.package_name} (Salida #{detail.departure_id})")
        print(f"  Fechas del viaje     : {detail.start_date} al {detail.end_date}")
        print(f"  Fecha contratación   : {detail.reservation_date}")
        print(f"  Precio unitario fijo : ${detail.unit_price_snapshot:,.0f} CLP")
        print(f"  Total pagado         : ${detail.total_paid:,.0f} CLP ({detail.passenger_count} pasajero(s))")
        print(f"  Itinerario histórico : {detail.itinerary_snapshot}")
        print(f"  Responsable agencia  : {detail.responsible_name or '(Pendiente de asignación)'}")

        print("\n  Pasajeros asociados a la reserva:")
        pax_cols = ["ID Pasajero", "Nombre Completo", "Documento", "Estado de Viaje"]
        pax_rows = [
            [px.id, px.full_name, px.document_id, px.status_label]
            for px in detail.passengers
        ]
        print_table(pax_cols, pax_rows)

        print("\n  Avance registrado por etapas del viaje:")
        prog_cols = ["ID Avance", "Pasajero", "Etapa", "Estado Etapa", "Actualización", "Responsable", "Notas"]
        prog_rows = [
            [
                pr.id,
                truncate_text(pr.passenger_name, 20),
                f"{pr.visit_order}. {pr.stage_name}",
                pr.status_label,
                pr.updated_at or "-",
                truncate_text(pr.responsible_name, 18),
                truncate_text(pr.notes, 24),
            ]
            for pr in detail.progress_records
        ]
        print_table(prog_cols, prog_rows)

    def _client_view_history_and_progress(self) -> None:
        assert self.current_user is not None
        while True:
            clear_screen()
            print_header("Mi Historial de Reservas y Seguimiento de Viaje")
            reservations = self.reservation_service.list_my_reservations(self.current_user)
            cols = ["ID Reserva", "Paquete", "Fechas Viaje", "Pasajeros", "Estado", "Monto Total"]
            rows = [
                [
                    r.id,
                    truncate_text(r.package_name, 26),
                    f"{r.start_date} a {r.end_date}",
                    r.passenger_count,
                    r.status_label,
                    f"${r.total_paid:,.0f}",
                ]
                for r in reservations
            ]
            print_table(cols, rows)

            if not reservations:
                pause()
                return

            res_id = prompt_int(
                "\nIngrese ID de Reserva para ver pasajeros, itinerario y avance por etapas (0 para volver)",
                min_val=0,
            )
            if res_id == 0:
                return

            try:
                detail = self.reservation_service.get_reservation_detail(self.current_user, res_id)
                self._render_reservation_detail(detail)
            except Exception as exc:
                print(f"\n  [ERROR] {exc}")
            pause()

    def _client_cancel_reservation(self) -> None:
        assert self.current_user is not None
        print_header("Cancelar una Reserva Activa")
        reservations = self.reservation_service.list_my_reservations(self.current_user)
        cancellable = [r for r in reservations if r.status not in ("cancelled", "completed")]
        cols = ["ID Reserva", "Paquete", "Fechas Viaje", "Pasajeros", "Estado", "Monto Total"]
        rows = [
            [
                r.id,
                truncate_text(r.package_name, 26),
                f"{r.start_date} a {r.end_date}",
                r.passenger_count,
                r.status_label,
                f"${r.total_paid:,.0f}",
            ]
            for r in cancellable
        ]
        print_table(cols, rows)

        if not cancellable:
            print("  No tiene reservas activas susceptibles de cancelación.")
            pause()
            return

        res_id = prompt_int("Ingrese el ID de la reserva a cancelar (0 para volver)", min_val=0)
        if res_id == 0:
            return

        confirm = prompt_text(f"¿Confirma cancelar la reserva #{res_id} y liberar sus cupos? (s/n)").lower()
        if confirm == "s":
            try:
                self.reservation_service.cancel_reservation(self.current_user, res_id)
                print(f"\n  [OK] Reserva #{res_id} cancelada y cupos restituidos a la salida.")
            except Exception as exc:
                print(f"\n  [ERROR] {exc}")
        else:
            print("  Operación cancelada.")
        pause()

    def _show_admin_menu(self) -> None:
        print_header("Panel Administrativo")
        print("1. Gestión de Destinos Turísticos (CRUD Completo)")
        print("2. Gestión de Paquetes Turísticos y Salidas Programadas")
        print("3. Gestión de Reservas y Registro de Avance por Etapas")
        print("4. Consultar Pasajeros por Paquete, Período y Estado")
        print("5. Ver Usuarios Registrados")
        print("9. Cerrar Sesión")
        print("-" * 78)

        option = prompt_text("Seleccione una opción")
        if option == "1":
            self._admin_destinations_menu()
        elif option == "2":
            self._admin_packages_menu()
        elif option == "3":
            self._admin_reservations_and_progress_menu()
        elif option == "4":
            self._admin_passengers_report()
        elif option == "5":
            self._admin_list_users()
        elif option == "9":
            self.current_user = None
            print("\n  [OK] Sesión cerrada correctamente.")
            pause()
        else:
            print("\n  [!] Opción inválida.")
            pause()

    def _admin_destinations_menu(self) -> None:
        while True:
            clear_screen()
            print_header("Gestión de Destinos Turísticos (CRUD)")
            destinations = self.destination_service.list_destinations(only_active=False)
            cols = ["ID", "Nombre", "País", "Descripción", "Costo Base", "Estado"]
            rows = [
                [
                    d.id,
                    d.name,
                    d.country,
                    truncate_text(d.description, 28),
                    f"${d.base_cost:,.0f}",
                    d.status_label,
                ]
                for d in destinations
            ]
            print_table(cols, rows)

            print("\n1. Registrar Nuevo Destino")
            print("2. Consultar Detalle / Buscar Destinos")
            print("3. Modificar Destino Existente")
            print("4. Retirar o Reactivar Destino (Conserva Historial)")
            print("5. Eliminar Destino Definitivamente (Solo sin paquetes asociados)")
            print("0. Volver")
            sub = prompt_text("Seleccione una opción")

            if sub == "1":
                self._admin_create_destination()
            elif sub == "2":
                self._admin_query_destination()
            elif sub == "3":
                self._admin_update_destination()
            elif sub == "4":
                self._admin_retire_or_reactivate_destination()
            elif sub == "5":
                self._admin_delete_destination()
            elif sub == "0":
                break
            else:
                print("\n  [!] Opción inválida.")
                pause()

    def _admin_create_destination(self) -> None:
        assert self.current_user is not None
        print_header("Registrar Nuevo Destino")
        name = prompt_text("Nombre del destino")
        country = prompt_text("País")
        description = prompt_text("Descripción breve (opcional)", required=False)
        base_cost = prompt_float("Costo base ($CLP, mayor a 0)", min_val=1.0)

        try:
            created = self.destination_service.create_destination(
                actor=self.current_user,
                name=name,
                country=country,
                base_cost=base_cost,
                description=description,
            )
            print(f"\n  [OK] Destino #{created.id} '{created.name} ({created.country})' registrado.")
        except Exception as exc:
            print(f"\n  [ERROR] No se pudo registrar el destino: {exc}")
        pause()

    def _admin_query_destination(self) -> None:
        print_header("Consultar o Buscar Destinos")
        print("1. Ver ficha detallada por ID")
        print("2. Buscar por nombre, país o descripción")
        mode = prompt_text("Seleccione (Enter para volver)", required=False)
        if mode == "1":
            dest_id = prompt_int("ID del destino", min_val=1)
            dest = self.destination_service.get_destination(dest_id)
            if not dest:
                print(f"\n  [ERROR] No existe un destino con ID {dest_id}.")
            else:
                assoc = self.destination_service.count_associated_packages(dest_id)
                print(f"\n  ID          : {dest.id}")
                print(f"  Nombre      : {dest.name}")
                print(f"  País        : {dest.country}")
                print(f"  Descripción : {dest.description or '(Sin descripción)'}")
                print(f"  Costo base  : ${dest.base_cost:,.0f} CLP")
                print(f"  Estado      : {dest.status_label}")
                print(f"  Uso         : Participa en {assoc} paquete(s) turístico(s)")
        elif mode == "2":
            term = prompt_text("Texto a buscar")
            results = self.destination_service.search_destinations(term, only_active=False)
            cols = ["ID", "Nombre", "País", "Descripción", "Costo Base", "Estado"]
            rows = [
                [d.id, d.name, d.country, truncate_text(d.description, 28), f"${d.base_cost:,.0f}", d.status_label]
                for d in results
            ]
            print_table(cols, rows)
        pause()

    def _admin_update_destination(self) -> None:
        assert self.current_user is not None
        print_header("Modificar Destino Existente")
        dest_id = prompt_int("ID del destino a modificar (0 para volver)", min_val=0)
        if dest_id == 0:
            return

        current = self.destination_service.get_destination(dest_id)
        if not current:
            print(f"\n  [ERROR] No existe un destino con ID {dest_id}.")
            pause()
            return

        print("  (Presione [ENTER] para mantener el valor actual)")
        new_name = prompt_text_default("Nombre", current.name)
        new_country = prompt_text_default("País", current.country)
        new_desc = prompt_text_default("Descripción", current.description)
        new_cost = prompt_float_default("Costo base ($CLP)", current.base_cost, min_val=1.0)

        try:
            ok = self.destination_service.update_destination(
                actor=self.current_user,
                destination_id=dest_id,
                name=new_name,
                country=new_country,
                base_cost=new_cost,
                is_active=current.is_active,
                description=new_desc,
            )
            if ok:
                print(f"\n  [OK] Destino #{dest_id} actualizado correctamente.")
            else:
                print("\n  [!] No se aplicaron cambios.")
        except Exception as exc:
            print(f"\n  [ERROR] No se pudo actualizar: {exc}")
        pause()

    def _admin_retire_or_reactivate_destination(self) -> None:
        assert self.current_user is not None
        print_header("Retirar o Reactivar Destino")
        dest_id = prompt_int("ID del destino (0 para volver)", min_val=0)
        if dest_id == 0:
            return

        current = self.destination_service.get_destination(dest_id)
        if not current:
            print(f"\n  [ERROR] No existe un destino con ID {dest_id}.")
            pause()
            return

        assoc = self.destination_service.count_associated_packages(dest_id)
        try:
            if current.is_active:
                if assoc > 0:
                    print(f"\n  [AVISO] '{current.name}' participa en {assoc} paquete(s).")
                    print("  Al retirarlo dejará de ofrecerse en nuevos paquetes, conservando el historial.")
                if prompt_text(f"¿Confirma retirar '{current.name}'? (s/n)").lower() == "s":
                    self.destination_service.retire_destination(self.current_user, dest_id)
                    print(f"\n  [OK] Destino #{dest_id} retirado conservando historial.")
            else:
                if prompt_text(f"'{current.name}' está retirado. ¿Desea reactivarlo? (s/n)").lower() == "s":
                    self.destination_service.reactivate_destination(self.current_user, dest_id)
                    print(f"\n  [OK] Destino #{dest_id} reactivado exitosamente.")
        except Exception as exc:
            print(f"\n  [ERROR] {exc}")
        pause()

    def _admin_delete_destination(self) -> None:
        assert self.current_user is not None
        print_header("Eliminar Destino Definitivamente")
        dest_id = prompt_int("ID del destino a eliminar (0 para volver)", min_val=0)
        if dest_id == 0:
            return

        current = self.destination_service.get_destination(dest_id)
        if not current:
            print(f"\n  [ERROR] No existe un destino con ID {dest_id}.")
            pause()
            return

        if prompt_text(f"¿Confirma eliminar físicamente '{current.name}'? (s/n)").lower() != "s":
            print("  Operación cancelada.")
            pause()
            return

        try:
            self.destination_service.delete_destination(self.current_user, dest_id)
            print(f"\n  [OK] Destino #{dest_id} eliminado definitivamente.")
        except Exception as exc:
            print(f"\n  [BLOQUEADO] {exc}")
        pause()

    def _admin_packages_menu(self) -> None:
        while True:
            clear_screen()
            print_header("Gestión de Paquetes Turísticos y Salidas Programadas")
            packages = self.package_service.list_packages(only_active=False)
            cols = ["ID", "Nombre Paquete", "Itinerario Ordenado", "Precio Base", "Salidas", "Cupos Abiertos"]
            rows = [
                [
                    pkg.id,
                    truncate_text(pkg.name, 24),
                    truncate_text(pkg.build_itinerary_snapshot(), 32),
                    f"${pkg.base_price:,.0f}",
                    len(pkg.departures),
                    pkg.total_available_slots,
                ]
                for pkg in packages
            ]
            print_table(cols, rows)

            print("\n1. Crear Nuevo Paquete Turístico (Mín. 2 Destinos en Orden + Salida Inicial)")
            print("2. Programar Nueva Salida para un Paquete Existente")
            print("3. Consultar Detalle Completo de un Paquete (Paradas y Salidas)")
            print("0. Volver")
            sub = prompt_text("Seleccione una opción")

            if sub == "1":
                self._admin_create_package()
            elif sub == "2":
                self._admin_schedule_departure()
            elif sub == "3":
                self._admin_view_package_detail()
            elif sub == "0":
                break
            else:
                print("\n  [!] Opción inválida.")
                pause()

    def _admin_create_package(self) -> None:
        assert self.current_user is not None
        print_header("Crear Nuevo Paquete Turístico")
        active_destinations = self.destination_service.list_destinations(only_active=True)
        if len(active_destinations) < 2:
            print("  [!] Se requieren al menos 2 destinos activos para armar un paquete.")
            pause()
            return

        name = prompt_text("Nombre del paquete")
        description = prompt_text("Descripción del recorrido (opcional)", required=False)

        print("\nDestinos activos disponibles (ingrese los IDs en el orden exacto de visita):")
        for d in active_destinations:
            print(f"  [{d.id}] {d.name} ({d.country}) - Costo base: ${d.base_cost:,.0f}")

        raw_ids = prompt_text("\nIDs de destinos en orden separados por coma (mínimo 2, ej: 1, 2, 3)")
        try:
            dest_ids = [int(part.strip()) for part in raw_ids.split(",") if part.strip()]
        except ValueError:
            print("\n  [ERROR] Debe ingresar únicamente números de ID separados por coma.")
            pause()
            return

        suggested = self.package_service.calculate_suggested_cost(dest_ids)
        print(f"\n  Costo base sugerido (suma de destinos): ${suggested:,.0f} CLP")
        custom_price = prompt_float(
            f"Precio base del paquete (ingrese 0 para usar ${suggested:,.0f})",
            min_val=0.0,
        )
        final_price = custom_price if custom_price > 0 else suggested

        print("\n--- Programación de la Primera Salida del Paquete ---")
        start_date = prompt_text("Fecha de inicio (AAAA-MM-DD)")
        end_date = prompt_text("Fecha de término (AAAA-MM-DD)")
        slots = prompt_int("Capacidad de cupos para esta salida", min_val=1)

        try:
            created = self.package_service.create_package(
                actor=self.current_user,
                name=name,
                destination_ids=dest_ids,
                description=description,
                base_price=final_price,
                start_date=start_date,
                end_date=end_date,
                departure_price=final_price,
                total_slots=slots,
            )
            print(f"\n  [OK] ¡Paquete #{created.id} '{created.name}' creado exitosamente!")
            print(f"  Itinerario: {created.build_itinerary_snapshot()}")
        except Exception as exc:
            print(f"\n  [ERROR] No se pudo crear el paquete: {exc}")
        pause()

    def _admin_schedule_departure(self) -> None:
        assert self.current_user is not None
        print_header("Programar Nueva Salida para un Paquete Existente")
        pkg_id = prompt_int("ID del paquete al que agregará una salida (0 para volver)", min_val=0)
        if pkg_id == 0:
            return

        pkg = self.package_service.get_package_detail(pkg_id)
        if not pkg:
            print(f"\n  [ERROR] No existe un paquete con ID {pkg_id}.")
            pause()
            return

        print(f"\n  Paquete    : {pkg.name} (Precio base: ${pkg.base_price:,.0f})")
        print(f"  Itinerario : {pkg.build_itinerary_snapshot()}")
        start_date = prompt_text("Fecha de inicio de la salida (AAAA-MM-DD)")
        end_date = prompt_text("Fecha de término de la salida (AAAA-MM-DD)")
        dep_price = prompt_float_default("Precio por pasajero en esta salida ($CLP)", pkg.base_price, min_val=1.0)
        total_slots = prompt_int("Cupos totales para esta salida", min_val=1)

        try:
            dep = self.package_service.schedule_departure(
                actor=self.current_user,
                package_id=pkg_id,
                start_date=start_date,
                end_date=end_date,
                total_slots=total_slots,
                price=dep_price,
            )
            print(
                f"\n  [OK] Salida #{dep.id} programada ({dep.start_date} al {dep.end_date}) "
                f"con {dep.total_slots} cupos a ${dep.price:,.0f} CLP."
            )
        except Exception as exc:
            print(f"\n  [ERROR] No se pudo programar la salida: {exc}")
        pause()

    def _admin_view_package_detail(self) -> None:
        print_header("Detalle de Paquete, Itinerario y Salidas")
        pkg_id = prompt_int("ID del paquete a consultar (0 para volver)", min_val=0)
        if pkg_id == 0:
            return

        pkg = self.package_service.get_package_detail(pkg_id)
        if not pkg:
            print(f"\n  [ERROR] No existe un paquete con ID {pkg_id}.")
            pause()
            return

        print(f"\n  ID Paquete  : {pkg.id} ({pkg.status_label})")
        print(f"  Nombre      : {pkg.name}")
        print(f"  Descripción : {pkg.description or '(Sin descripción)'}")
        print(f"  Precio base : ${pkg.base_price:,.0f} CLP")

        print("\n  Paradas del itinerario en orden de visita:")
        stop_cols = ["Orden", "ID Destino", "Destino", "País", "Costo Base", "Estado Destino"]
        stop_rows = [
            [
                s.visit_order,
                s.destination_id,
                s.destination_name,
                s.destination_country,
                f"${s.base_cost:,.0f}",
                "ACTIVO" if s.is_destination_active else "RETIRADO",
            ]
            for s in pkg.get_itinerary()
        ]
        print_table(stop_cols, stop_rows)

        print("\n  Salidas programadas del paquete:")
        dep_cols = ["ID Salida", "Fecha Inicio", "Fecha Término", "Precio p/p", "Cupos Disp.", "Estado"]
        dep_rows = [
            [
                d.id,
                d.start_date,
                d.end_date,
                f"${d.price:,.0f}",
                f"{d.available_slots}/{d.total_slots}",
                d.status_label,
            ]
            for d in pkg.departures
        ]
        print_table(dep_cols, dep_rows)
        pause()

    def _admin_reservations_and_progress_menu(self) -> None:
        assert self.current_user is not None
        while True:
            clear_screen()
            print_header("Reservas del Sistema y Seguimiento por Etapas")
            reservations = self.reservation_service.list_all_reservations(self.current_user)
            cols = ["ID", "Cliente Titular", "Correo", "Paquete", "Fechas Salida", "Pax", "Estado", "Total"]
            rows = [
                [
                    r.id,
                    truncate_text(r.user_name, 18),
                    truncate_text(r.user_email, 22),
                    truncate_text(r.package_name, 22),
                    f"{r.start_date} a {r.end_date}",
                    r.passenger_count,
                    r.status_label,
                    f"${r.total_paid:,.0f}",
                ]
                for r in reservations
            ]
            print_table(cols, rows)

            print("\n1. Ver Detalle Completo, Pasajeros e Historial de una Reserva")
            print("2. Registrar / Actualizar Avance por Etapa de un Viaje")
            print("0. Volver")
            sub = prompt_text("Seleccione una opción")

            if sub == "1":
                res_id = prompt_int("ID de la reserva a consultar (0 para cancelar)", min_val=0)
                if res_id > 0:
                    try:
                        detail = self.reservation_service.get_reservation_detail(self.current_user, res_id)
                        self._render_reservation_detail(detail)
                    except Exception as exc:
                        print(f"\n  [ERROR] {exc}")
                    pause()
            elif sub == "2":
                self._admin_update_stage_progress()
            elif sub == "0":
                break
            else:
                print("\n  [!] Opción inválida.")
                pause()

    def _admin_update_stage_progress(self) -> None:
        assert self.current_user is not None
        res_id = prompt_int("Ingrese el ID de la Reserva cuyo avance actualizará (0 para volver)", min_val=0)
        if res_id == 0:
            return

        try:
            detail = self.reservation_service.get_reservation_detail(self.current_user, res_id)
        except Exception as exc:
            print(f"\n  [ERROR] {exc}")
            pause()
            return

        self._render_reservation_detail(detail)
        if not detail.progress_records:
            pause()
            return

        prog_id = prompt_int("\nIngrese el 'ID Avance' de la etapa que desea actualizar (0 para cancelar)", min_val=0)
        if prog_id == 0:
            return

        print("\nEstados disponibles para la etapa:")
        print("  1. Pendiente")
        print("  2. En curso")
        print("  3. Completada")
        st_choice = prompt_text("Seleccione el nuevo estado (1/2/3)")
        status_map = {"1": "pending", "2": "in_progress", "3": "completed"}
        if st_choice not in status_map:
            print("\n  [!] Selección de estado inválida.")
            pause()
            return

        notes = prompt_text("Observaciones / notas de la etapa (opcional)", required=False)

        try:
            updated = self.trip_progress_service.update_stage_progress(
                actor=self.current_user,
                progress_id=prog_id,
                new_status=status_map[st_choice],
                notes=notes,
            )
            print(
                f"\n  [OK] Etapa '{updated.visit_order}. {updated.stage_name}' de "
                f"'{updated.passenger_name}' actualizada a {updated.status_label} "
                f"(Responsable: {updated.responsible_name} | Fecha: {updated.updated_at})."
            )
        except Exception as exc:
            print(f"\n  [ERROR] No se pudo registrar el avance: {exc}")
        pause()

    def _admin_passengers_report(self) -> None:
        assert self.current_user is not None
        print_header("Consulta de Pasajeros por Paquete, Período y Estado")
        print("  (Presione [ENTER] en cualquier filtro para incluir todos los registros)\n")

        pkg_id = prompt_optional_int("Filtrar por ID de Paquete (Enter = Todos)", min_val=1)
        date_from = prompt_text("Fecha de salida desde AAAA-MM-DD (Enter = Sin límite)", required=False)
        date_to = prompt_text("Fecha de salida hasta AAAA-MM-DD (Enter = Sin límite)", required=False)

        print("\nFiltrar por Estado de Viaje del Pasajero:")
        print("  1. Pendiente   |   2. Viajando   |   3. Finalizado   |   4. Cancelado   |   Enter = Todos")
        st_opt = prompt_text("Seleccione filtro de estado", required=False)
        st_map = {"1": "pending", "2": "traveling", "3": "completed", "4": "cancelled", "": None}
        if st_opt not in st_map:
            print("\n  [!] Opción de filtro inválida.")
            pause()
            return

        try:
            records = self.trip_progress_service.query_passengers_report(
                actor=self.current_user,
                package_id=pkg_id,
                date_from=date_from,
                date_to=date_to,
                travel_status=st_map[st_opt],
            )
            cols = [
                "ID Pax",
                "Nombre Pasajero",
                "Documento",
                "Estado Viaje",
                "Reserva #",
                "Paquete",
                "Período Salida",
            ]
            rows = [
                [
                    rec["passenger_id"],
                    truncate_text(rec["passenger_name"], 20),
                    rec["document_id"],
                    rec["travel_status_label"],
                    rec["reservation_id"],
                    truncate_text(rec["package_name"], 22),
                    f"{rec['start_date']} a {rec['end_date']}",
                ]
                for rec in records
            ]
            print()
            print_table(cols, rows)
            print(f"\n  Total de pasajeros encontrados: {len(records)}")
        except Exception as exc:
            print(f"\n  [ERROR] {exc}")
        pause()

    def _admin_list_users(self) -> None:
        assert self.current_user is not None
        print_header("Usuarios Registrados en el Sistema")
        try:
            users = self.auth_service.list_users(self.current_user)
            cols = ["ID", "Nombre Completo", "Correo Electrónico", "Rol", "Fecha Registro"]
            rows = [
                [u.id, u.full_name, u.email, u.role_label, u.created_at or "-"]
                for u in users
            ]
            print_table(cols, rows)
        except Exception as exc:
            print(f"\n  [ERROR] {exc}")
        pause()

    def _show_assistant_menu(self) -> None:
        print_header("Panel Operativo — Asistente de Viajes")
        print("1. Consultar Paquetes Turísticos y Salidas Programadas")
        print("2. Registrar Cliente y Asociarlo a un Viaje (Control de Cupos)")
        print("3. Consultar Pasajeros Asociados a un Viaje")
        print("4. Actualizar Estado de Destino del Itinerario (Pendiente -> En curso -> Finalizado)")
        print("5. Consultar Seguimiento General del Viaje y Bitácora")
        print("6. Finalizar Viaje (Solo con Todos los Destinos Finalizados)")
        print("0. Cerrar Sesión")
        print("-" * 78)

        option = prompt_text("Seleccione una opción")
        if option == "1":
            self._assistant_list_packages_and_departures()
        elif option == "2":
            self._assistant_register_and_assign_client()
        elif option == "3":
            self._assistant_list_departure_passengers()
        elif option == "4":
            self._assistant_update_destination_stage()
        elif option == "5":
            self._assistant_view_departure_tracking()
        elif option == "6":
            self._assistant_finalize_trip()
        elif option == "0":
            self.current_user = None
            print("\n  [OK] Sesión cerrada correctamente.")
            pause()
        else:
            print("\n  [!] Opción inválida. Intente nuevamente.")
            pause()

    def _print_all_departures_table(self) -> List[Dict]:
        packages = self.package_service.list_packages(only_active=False)
        flat_departures: List[Dict] = []
        rows = []
        for pkg in packages:
            itinerary = pkg.build_itinerary_snapshot()
            for dep in pkg.departures:
                flat_departures.append({"dep": dep, "pkg": pkg, "itinerary": itinerary})
                rows.append(
                    [
                        dep.id,
                        truncate_text(pkg.name, 22),
                        truncate_text(itinerary, 26),
                        f"{dep.start_date} a {dep.end_date}",
                        f"${dep.price:,.0f}",
                        f"{dep.available_slots}/{dep.total_slots}",
                        dep.status_label,
                    ]
                )
        cols = ["ID Salida", "Paquete", "Itinerario", "Fechas", "Precio", "Cupos", "Estado"]
        print_table(cols, rows)
        return flat_departures

    def _assistant_list_packages_and_departures(self) -> None:
        assert self.current_user is not None
        print_header("Paquetes Turísticos y Salidas Programadas")
        packages = self.package_service.list_packages(only_active=False)
        pkg_cols = ["ID", "Paquete", "Itinerario (Orden)", "Costo Base", "Salidas", "Estado"]
        pkg_rows = [
            [
                p.id,
                truncate_text(p.name, 22),
                truncate_text(p.build_itinerary_snapshot(), 30),
                f"${p.base_price:,.0f}",
                len(p.departures),
                p.status_label,
            ]
            for p in packages
        ]
        print_table(pkg_cols, pkg_rows)
        print("\nDetalle de Salidas Programadas:")
        self._print_all_departures_table()
        pause()

    def _assistant_register_and_assign_client(self) -> None:
        assert self.current_user is not None
        while True:
            print_header("Registrar Cliente y Asociar a un Viaje (Control de Cupos)")
            all_deps = self._print_all_departures_table()
            if not all_deps:
                print("\n  [!] No existen salidas programadas.")
                pause()
                return

            dep_id = prompt_int("\nIngrese el ID de la Salida (0 para volver)", min_val=0)
            if dep_id == 0:
                return

            selected = next((item for item in all_deps if item["dep"].id == dep_id), None)
            if not selected:
                print(f"\n  [RECHAZADO] No existe una salida programada con ID {dep_id}. Elija otra salida.")
                pause()
                continue

            dep = selected["dep"]
            if dep.status != "open" or dep.available_slots < 1:
                print(
                    f"\n  [RECHAZADO] Sin cupos disponibles en la salida #{dep.id} "
                    f"(estado: {dep.status_label}, cupos: {dep.available_slots}/{dep.total_slots})."
                )
                print("  No se puede continuar con el registro. Elija otra salida.")
                pause()
                continue

            pax_count = prompt_int(
                f"Cantidad de pasajeros a asociar (cupos disponibles: {dep.available_slots}, 0 para volver)",
                min_val=0,
            )
            if pax_count == 0:
                continue
            if pax_count > dep.available_slots:
                print(
                    f"\n  [RECHAZADO] Cupos insuficientes: solicitó {pax_count} y solo quedan "
                    f"{dep.available_slots} disponible(s). No se registrará ningún cliente."
                )
                pause()
                continue

            print("\nTipo de cliente titular de la reserva:")
            print("  1. Registrar un cliente nuevo")
            print("  2. Asociar un cliente ya registrado")
            print("  0. Volver a elegir salida")
            mode = prompt_text("Seleccione una opción")
            if mode == "0":
                continue
            if mode not in ("1", "2"):
                print("\n  [!] Opción inválida.")
                pause()
                continue

            client_name = ""
            client_email = ""
            client_password = ""
            if mode == "1":
                client_name = prompt_text("Nombre completo del nuevo cliente")
                client_email = prompt_text("Correo electrónico del nuevo cliente")
                print("  (Requisitos clave: mín. 8 caracteres, mayúscula, minúscula y número o símbolo)")
                client_password = prompt_password("Contraseña para el nuevo cliente")
            else:
                clear_screen()
                print_header(f"Clientes Registrados — Asociar a Salida #{dep.id} ({selected['pkg'].name})")
                clients = self.auth_service.list_clients(self.current_user)
                if not clients:
                    print("\n  [!] No existen clientes registrados todavía. Use la opción 1 para registrar uno nuevo.")
                    pause()
                    continue
                c_cols = ["ID", "Nombre Completo", "Correo Electrónico"]
                c_rows = [[c.id, c.full_name, c.email] for c in clients]
                print_table(c_cols, c_rows)
                raw_client = prompt_text("\nIngrese el ID o Correo del cliente (0 para volver)")
                if raw_client == "0":
                    continue
                if raw_client.isdigit():
                    found = next((c for c in clients if c.id == int(raw_client)), None)
                    if not found:
                        print(f"\n  [RECHAZADO] No existe un cliente registrado con ID {raw_client}.")
                        pause()
                        continue
                    client_email = found.email
                    print(f"  -> Cliente seleccionado: {found.full_name} <{found.email}>")
                else:
                    client_email = raw_client

            passengers_data = []
            for idx in range(1, pax_count + 1):
                print(f"\n  --- Pasajero #{idx} de {pax_count} ---")
                p_name = prompt_text("  Nombre completo del pasajero")
                p_doc = prompt_text("  RUT / Pasaporte / Documento")
                passengers_data.append({"full_name": p_name, "document_id": p_doc})

            try:
                if mode == "1":
                    created = self.reservation_service.register_client_and_assign_to_departure(
                        actor=self.current_user,
                        departure_id=dep_id,
                        client_full_name=client_name,
                        client_email=client_email,
                        client_password=client_password,
                        passengers_data=passengers_data,
                    )
                else:
                    created = self.reservation_service.assign_existing_client_to_departure(
                        actor=self.current_user,
                        departure_id=dep_id,
                        client_email=client_email,
                        passengers_data=passengers_data,
                    )
                print(
                    f"\n  [OK] Reserva #{created.id} confirmada para '{created.user_name}' "
                    f"({created.passenger_count} pasajero(s), total ${created.total_paid:,.0f})."
                )
                print(f"       Itinerario: {created.itinerary_snapshot}")
                pause()
                return
            except Exception as exc:
                print(f"\n  [RECHAZADO] {exc}")
                print("  Regresando a la selección de salida sin modificar datos.")
                pause()

    def _assistant_list_departure_passengers(self) -> None:
        assert self.current_user is not None
        print_header("Consultar Pasajeros Asociados a un Viaje")
        all_deps = self._print_all_departures_table()
        if not all_deps:
            print("\n  [!] No existen salidas programadas.")
            pause()
            return

        dep_id = prompt_int("\nIngrese el ID de la Salida a consultar (0 para volver)", min_val=0)
        if dep_id == 0:
            return

        try:
            passengers = self.trip_progress_service.list_departure_passengers(self.current_user, dep_id)
            cols = ["ID Pax", "Pasajero", "Documento", "Estado", "Reserva #", "Cliente Titular", "Responsable"]
            rows = [
                [
                    p["passenger_id"],
                    truncate_text(p["passenger_name"], 20),
                    p["document_id"],
                    p["travel_status_label"],
                    p["reservation_id"],
                    truncate_text(p["client_name"], 18),
                    truncate_text(p["responsible_name"] or "-", 16),
                ]
                for p in passengers
            ]
            print(f"\nPasajeros asociados a la Salida #{dep_id}:")
            print_table(cols, rows)
            print(f"\n  Total de pasajeros activos/completados: {len(passengers)}")
        except Exception as exc:
            print(f"\n  [ERROR] {exc}")
        pause()

    def _print_departure_stages_table(self, tracking: Dict) -> None:
        print(
            f"\n  Salida #{tracking['departure_id']} | Paquete: {tracking['package_name']} | "
            f"Estado: {tracking['status_label']} | Avance: {tracking['completed_stages']}/{tracking['total_stages']} "
            f"({tracking['progress_percent']}%)"
        )
        cols = ["Orden", "Destino", "País", "Estado", "Última Act.", "Responsable", "Notas"]
        rows = [
            [
                s.visit_order,
                truncate_text(s.destination_name, 20),
                truncate_text(s.destination_country, 12),
                s.status_label,
                s.updated_at or "-",
                truncate_text(s.responsible_name or "-", 16),
                truncate_text(s.notes or "-", 20),
            ]
            for s in tracking["stages"]
        ]
        print_table(cols, rows)

    def _assistant_update_destination_stage(self, preselected_departure_id: Optional[int] = None) -> None:
        assert self.current_user is not None
        dep_id = preselected_departure_id
        if dep_id is None:
            print_header("Actualizar Estado de Destino del Itinerario")
            all_deps = self._print_all_departures_table()
            if not all_deps:
                print("\n  [!] No existen salidas programadas.")
                pause()
                return
            dep_id = prompt_int("\nIngrese el ID de la Salida (0 para volver)", min_val=0)
            if dep_id == 0:
                return

        while True:
            print_header(f"Gestión Secuencial de Destinos — Salida #{dep_id}")
            try:
                tracking = self.trip_progress_service.get_departure_tracking(self.current_user, dep_id)
            except Exception as exc:
                print(f"\n  [ERROR] {exc}")
                pause()
                return

            self._print_departure_stages_table(tracking)
            if tracking["status"] in ("completed", "cancelled"):
                print(f"\n  [!] Esta salida está en estado {tracking['status_label']} y no admite cambios.")
                pause()
                return

            visit_order = prompt_int(
                "\nIngrese el número de Orden del destino a actualizar (0 para volver)",
                min_val=0,
            )
            if visit_order == 0:
                return

            print("\nNuevo estado del destino:")
            print("  1. En curso   (requiere destino anterior Finalizado y ningún otro En curso)")
            print("  2. Finalizado (requiere que este destino esté actualmente En curso)")
            print("  0. Cancelar y volver a seleccionar etapa")
            st_opt = prompt_text("Seleccione nuevo estado")
            if st_opt == "0":
                continue
            st_map = {"1": "in_progress", "2": "completed"}
            if st_opt not in st_map:
                print("\n  [!] Opción inválida. Regresando a la selección de etapa.")
                pause()
                continue

            notes = prompt_text("Observaciones (opcional)", required=False)
            try:
                updated = self.trip_progress_service.update_departure_stage(
                    actor=self.current_user,
                    departure_id=dep_id,
                    visit_order=visit_order,
                    new_status=st_map[st_opt],
                    notes=notes,
                )
                print(
                    f"\n  [OK] Destino #{updated.visit_order} ({updated.destination_name}) "
                    f"actualizado a '{updated.status_label}' y registrado en la bitácora."
                )
            except Exception as exc:
                print(f"\n  [RECHAZADO] {exc}")
                print("  No se aplicó ningún cambio. Corrija la etapa para continuar.")
            pause()

    def _assistant_view_departure_tracking(self) -> None:
        assert self.current_user is not None
        print_header("Seguimiento General del Viaje y Bitácora")
        all_deps = self._print_all_departures_table()
        if not all_deps:
            print("\n  [!] No existen salidas programadas.")
            pause()
            return

        dep_id = prompt_int("\nIngrese el ID de la Salida a consultar (0 para volver)", min_val=0)
        if dep_id == 0:
            return

        try:
            tracking = self.trip_progress_service.get_departure_tracking(self.current_user, dep_id)
            self._print_departure_stages_table(tracking)

            print("\nBitácora Histórica de Actualizaciones:")
            log_cols = ["Fecha/Hora", "Destino", "Anterior", "Nuevo", "Responsable", "Observaciones"]
            log_rows = [
                [
                    lg.updated_at or "-",
                    truncate_text(
                        f"#{lg.visit_order} {lg.destination_name}" if lg.visit_order else lg.destination_name,
                        22,
                    ),
                    lg.previous_label,
                    lg.new_label,
                    truncate_text(lg.responsible_name, 16),
                    truncate_text(lg.notes or "-", 24),
                ]
                for lg in tracking["logs"]
            ]
            print_table(log_cols, log_rows)
        except Exception as exc:
            print(f"\n  [ERROR] {exc}")
        pause()

    def _assistant_finalize_trip(self) -> None:
        assert self.current_user is not None
        print_header("Finalizar Viaje (Cierre de Salida)")
        all_deps = self._print_all_departures_table()
        if not all_deps:
            print("\n  [!] No existen salidas programadas.")
            pause()
            return

        dep_id = prompt_int("\nIngrese el ID de la Salida a finalizar (0 para volver)", min_val=0)
        if dep_id == 0:
            return

        try:
            tracking = self.trip_progress_service.get_departure_tracking(self.current_user, dep_id)
            self._print_departure_stages_table(tracking)
        except Exception as exc:
            print(f"\n  [ERROR] {exc}")
            pause()
            return

        if not tracking["all_completed"]:
            try:
                self.trip_progress_service.finalize_departure_trip(self.current_user, dep_id)
            except Exception as exc:
                print(f"\n  [RECHAZADO] {exc}")
            go_back = prompt_text("¿Desea regresar ahora a actualizar los destinos pendientes? (S/N)").upper()
            if go_back == "S":
                self._assistant_update_destination_stage(preselected_departure_id=dep_id)
            return

        confirm = prompt_text(f"¿Confirma finalizar definitivamente la Salida #{dep_id}? (S/N)").upper()
        if confirm != "S":
            print("\n  [!] Operación cancelada.")
            pause()
            return

        notes = prompt_text("Observación de cierre (opcional)", required=False)
        try:
            res = self.trip_progress_service.finalize_departure_trip(
                actor=self.current_user,
                departure_id=dep_id,
                notes=notes,
            )
            print(
                f"\n  [OK] Viaje finalizado correctamente para Salida #{res['departure_id']} "
                f"({res['package_name']}). Reservas cerradas: {res['finalized_reservations']}."
            )
        except Exception as exc:
            print(f"\n  [RECHAZADO] {exc}")
        pause()

def start_application() -> None:
    app = ConsoleApplication()
    app.run()
