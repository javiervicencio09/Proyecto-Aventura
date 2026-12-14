"""
Comprehensive Automated Test Suite for Viajes Aventura (Sprints 1, 2, and 3).
Validates Persistence, Domain, Service (RBAC + Transactions), and Presentation layers.
"""
import os
import sys
import tempfile
import unittest
import uuid
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.domain import (
    Destination,
    ItineraryStop,
    PackageDeparture,
    Passenger,
    PermissionDeniedError,
    Reservation,
    TravelPackage,
    TripProgress,
    User,
    hash_password,
    validate_email_format,
    validate_password_strength,
    verify_password,
)
from src.persistence.connection import close_connection, get_engine, open_connection
from src.persistence.database import initialize_database, seed_initial_data
from src.presentation.console_ui import parse_numeric_amount
from src.presentation.main_menu import ConsoleApplication
from src.services import (
    AuthService,
    DestinationService,
    PackageService,
    ReservationService,
    TripProgressService,
)


class TestViajesAventuraLayers(unittest.TestCase):
    """End-to-end and unit tests across all architectural layers and business rules."""

    @classmethod
    def setUpClass(cls) -> None:
        """Uses an isolated temporary SQLite database when running under sqlite engine."""
        cls._original_db_name = os.environ.get("DB_NAME")
        if get_engine() == "sqlite":
            cls._tmp_dir = tempfile.TemporaryDirectory()
            os.environ["DB_NAME"] = str(Path(cls._tmp_dir.name) / "test_viajes_aventura.db")
        else:
            cls._tmp_dir = None

        initialize_database()
        seed_initial_data()

        cls.auth_service = AuthService()
        cls.destination_service = DestinationService()
        cls.package_service = PackageService()
        cls.reservation_service = ReservationService()
        cls.trip_progress_service = TripProgressService()

        cls.admin_user = cls.auth_service.authenticate("admin@aventura.cl", "Admin1234!")
        cls.client_ana = cls.auth_service.authenticate("cliente@aventura.cl", "Cliente1234!")
        cls.client_pedro = cls.auth_service.authenticate("pedro@aventura.cl", "Cliente1234!")

    @classmethod
    def tearDownClass(cls) -> None:
        if cls._original_db_name is not None:
            os.environ["DB_NAME"] = cls._original_db_name
        elif "DB_NAME" in os.environ and cls._tmp_dir is not None:
            del os.environ["DB_NAME"]
        if cls._tmp_dir is not None:
            try:
                cls._tmp_dir.cleanup()
            except Exception:
                pass

    # ==========================================================================
    # 1. PERSISTENCE & SECURITY TESTS
    # ==========================================================================
    def test_01_persistence_connection_and_v2_tables(self) -> None:
        """Verifies database connection and presence of all 8 Physical Model v2 tables."""
        conn = open_connection()
        self.assertIsNotNone(conn)
        cursor = conn.cursor()
        if get_engine() == "sqlite":
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = [row[0] for row in cursor.fetchall()]
        else:
            cursor.execute("SHOW TABLES;")
            tables = [list(row.values())[0] for row in cursor.fetchall()]
        cursor.close()
        close_connection(conn)

        expected = [
            "users",
            "destinations",
            "packages",
            "package_destinations",
            "package_departures",
            "reservations",
            "reservation_passengers",
            "trip_progress",
        ]
        for tbl in expected:
            self.assertIn(tbl, tables, f"Table '{tbl}' must exist in Physical Model v2.")

    def test_02_security_pbkdf2_and_strict_two_roles(self) -> None:
        """Verifies PBKDF2 hashing with unique salts and rejection of removed 'operador' role."""
        pwd = "ClaveUltraSegura2026!"
        h1 = hash_password(pwd)
        h2 = hash_password(pwd)
        self.assertNotEqual(h1, h2)
        self.assertTrue(verify_password(pwd, h1))
        self.assertTrue(verify_password(pwd, h2))
        self.assertFalse(verify_password("ClaveIncorrecta", h1))

        ok_weak, _ = validate_password_strength("corta")
        self.assertFalse(ok_weak)
        ok_strong, _ = validate_password_strength(pwd)
        self.assertTrue(ok_strong)
        self.assertTrue(validate_email_format("ana.martinez@aventura.cl"))
        self.assertFalse(validate_email_format("correo-invalido"))

        # Strict two-role policy: 'operador' must be rejected
        with self.assertRaises(ValueError):
            User(full_name="Operador Antiguo", email="op@aventura.cl", password_hash=h1, role="operador")

    # ==========================================================================
    # 2. DOMAIN ENTITIES (POO INVARIANTS & METHODS)
    # ==========================================================================
    def test_03_domain_entities_validation_and_methods(self) -> None:
        """Verifies domain methods matching UML Class Diagram (retire, deduct_slots, validate_itinerary)."""
        with self.assertRaises(ValueError):
            Destination(name="X", country="Chile", base_cost=10000)
        with self.assertRaises(ValueError):
            Destination(name="Valdivia", country="", base_cost=10000)
        with self.assertRaises(ValueError):
            Destination(name="Valdivia", country="Chile", base_cost=-50)

        d1 = Destination(id=10, name="Valdivia", country="Chile", base_cost=100000)
        d2 = Destination(id=11, name="Bariloche", country="Argentina", base_cost=150000)
        d1.retire()
        self.assertFalse(d1.is_active)
        d1.reactivate()
        self.assertTrue(d1.is_active)

        pkg = TravelPackage(name="Cruce de Lagos", base_price=250000)
        pkg.add_stop(d1, 1)
        # Single destination must fail validate_itinerary()
        with self.assertRaises(ValueError):
            pkg.validate_itinerary()
        pkg.add_stop(d2, 2)
        pkg.validate_itinerary()
        self.assertEqual(pkg.calculate_base_price(), 250000.0)

        dep = PackageDeparture(
            package_id=1,
            start_date="2026-12-10",
            end_date="2026-12-15",
            price=250000,
            total_slots=3,
        )
        self.assertTrue(dep.has_availability(3))
        dep.deduct_slots(3)
        self.assertEqual(dep.available_slots, 0)
        self.assertEqual(dep.status, "closed")
        dep.restore_slots(2)
        self.assertEqual(dep.available_slots, 2)
        self.assertEqual(dep.status, "open")

        with self.assertRaises(ValueError):
            ItineraryStop(destination_id=1, visit_order=0)
        with self.assertRaises(ValueError):
            Passenger(full_name="Ana", document_id="12")
        with self.assertRaises(ValueError):
            TripProgress(
                reservation_id=1,
                passenger_id=1,
                package_destination_id=1,
                updated_by_user_id=1,
                stage_status="invalid",
            )

    # ==========================================================================
    # 3. SERVICE LAYER AUTHORIZATION (RBAC)
    # ==========================================================================
    def test_04_service_layer_enforces_role_permissions(self) -> None:
        """Verifies services reject unauthenticated and unauthorized client requests."""
        self.assertIsNotNone(self.admin_user)
        self.assertIsNotNone(self.client_ana)
        assert self.client_ana is not None

        # Client cannot manage destinations, packages, departures, users, stage updates, or reports
        with self.assertRaises(PermissionDeniedError):
            self.destination_service.create_destination(self.client_ana, "Iquique", "Chile", 130000)
        with self.assertRaises(PermissionDeniedError):
            self.package_service.create_package(self.client_ana, "Paquete Ilegal", [1, 2])
        with self.assertRaises(PermissionDeniedError):
            self.reservation_service.list_all_reservations(self.client_ana)
        with self.assertRaises(PermissionDeniedError):
            self.auth_service.list_users(self.client_ana)
        with self.assertRaises(PermissionDeniedError):
            self.trip_progress_service.query_passengers_report(self.client_ana)
        with self.assertRaises(PermissionDeniedError):
            self.reservation_service.list_my_reservations(None)  # type: ignore[arg-type]

    # ==========================================================================
    # 4. MILESTONE 1: DESTINATIONS CRUD & RETIREMENT POLICY
    # ==========================================================================
    def test_05_milestone1_destinations_crud_and_history_protection(self) -> None:
        """Verifies full CRUD of Destinations, uniqueness, logical retirement, and delete blocking."""
        assert self.admin_user is not None
        unique_name = f"Puerto Varas {uuid.uuid4().hex[:6]}"
        created = self.destination_service.create_destination(
            actor=self.admin_user,
            name=unique_name,
            country="Chile",
            base_cost=140000.0,
            description="Lago Llanquihue y volcán Osorno.",
        )
        self.assertIsNotNone(created.id)
        assert created.id is not None

        # Duplicate name rejected case-insensitively
        with self.assertRaises(ValueError):
            self.destination_service.create_destination(
                self.admin_user, unique_name.lower(), "Chile", 120000.0
            )

        # Search and update
        found = self.destination_service.search_destinations("Llanquihue")
        self.assertTrue(any(d.id == created.id for d in found))

        updated_name = f"Puerto Varas Lacustre {uuid.uuid4().hex[:6]}"
        self.assertTrue(
            self.destination_service.update_destination(
                actor=self.admin_user,
                destination_id=created.id,
                name=updated_name,
                country="Chile",
                base_cost=165000.0,
                description="Circuito lacustre actualizado.",
            )
        )
        # Simulate restart with fresh service instance
        reloaded = DestinationService().get_destination(created.id)
        self.assertIsNotNone(reloaded)
        assert reloaded is not None
        self.assertEqual(reloaded.name, updated_name)
        self.assertEqual(reloaded.base_cost, 165000.0)

        # Retire and reactivate
        self.assertTrue(self.destination_service.retire_destination(self.admin_user, created.id))
        self.assertFalse(self.destination_service.get_destination(created.id).is_active)  # type: ignore[union-attr]
        self.assertTrue(self.destination_service.reactivate_destination(self.admin_user, created.id))

        # Associate with a 2-destination package -> physical deletion must be blocked
        aux_dest = self.destination_service.create_destination(
            self.admin_user, f"Frutillar {uuid.uuid4().hex[:6]}", "Chile", 95000.0
        )
        assert aux_dest.id is not None
        self.package_service.create_package(
            actor=self.admin_user,
            name=f"Ruta del Lago {uuid.uuid4().hex[:6]}",
            destination_ids=[created.id, aux_dest.id],
            start_date="2027-03-01",
            end_date="2027-03-05",
            total_slots=6,
        )
        with self.assertRaises(ValueError):
            self.destination_service.delete_destination(self.admin_user, created.id)

        # Unused destination CAN be physically deleted
        unused = self.destination_service.create_destination(
            self.admin_user, f"Temporal {uuid.uuid4().hex[:6]}", "Chile", 80000.0
        )
        assert unused.id is not None
        self.assertTrue(self.destination_service.delete_destination(self.admin_user, unused.id))
        self.assertIsNone(self.destination_service.get_destination(unused.id))

    # ==========================================================================
    # 5. MILESTONE 2: PACKAGES (>= 2 STOPS) & MULTIPLE DEPARTURES
    # ==========================================================================
    def test_06_milestone2_package_rules_and_multiple_departures(self) -> None:
        """Verifies >= 2 distinct active destinations rule and independent scheduled departures."""
        assert self.admin_user is not None

        # Only 1 destination -> rejected
        with self.assertRaises(ValueError):
            self.package_service.create_package(self.admin_user, "Paquete Incompleto", [1])

        # Duplicate destination -> rejected
        with self.assertRaises(ValueError):
            self.package_service.create_package(self.admin_user, "Paquete Repetido", [1, 1])

        pkg = self.package_service.create_package(
            actor=self.admin_user,
            name=f"Andes Binacional {uuid.uuid4().hex[:6]}",
            destination_ids=[1, 2],
            description="Santiago a Mendoza.",
            start_date="2027-04-01",
            end_date="2027-04-06",
            total_slots=5,
        )
        assert pkg.id is not None
        self.assertEqual(len(pkg.stops), 2)
        self.assertEqual(len(pkg.departures), 1)
        self.assertEqual(pkg.base_price, 300000.0)  # 120000 + 180000

        # Schedule a second departure on different dates with different price and capacity
        dep2 = self.package_service.schedule_departure(
            actor=self.admin_user,
            package_id=pkg.id,
            start_date="2027-05-10",
            end_date="2027-05-15",
            total_slots=12,
            price=340000.0,
        )
        self.assertIsNotNone(dep2.id)

        refreshed = self.package_service.get_package_detail(pkg.id)
        assert refreshed is not None
        self.assertEqual(len(refreshed.departures), 2)
        self.assertEqual(refreshed.departures[0].total_slots, 5)
        self.assertEqual(refreshed.departures[1].total_slots, 12)
        self.assertEqual(refreshed.departures[1].price, 340000.0)

    # ==========================================================================
    # 6. MILESTONE 3: MINI CHALLENGE (3 SLOTS) & MULTI-PASSENGER ISOLATION
    # ==========================================================================
    def test_07_milestone3_three_slots_mini_challenge_and_privacy(self) -> None:
        """
        Reproduces the PDF 2 Slide 7 Mini Challenge (departure with 3 slots):
        1. Ana books for 2 passengers -> Confirmed (1 slot left).
        2. Pedro requests 2 passengers -> Rejected (still 1 slot left).
        3. Sofia books for 1 passenger -> Confirmed (0 slots left, departure closes).
        Also verifies client isolation (Pedro cannot read or cancel Ana's reservation).
        """
        assert self.admin_user is not None
        assert self.client_ana is not None
        assert self.client_pedro is not None

        sofia = self.auth_service.register_client(
            "Sofía Rojas", f"sofia_{uuid.uuid4().hex[:6]}@aventura.cl", "Sofia2026!"
        )

        pkg = self.package_service.create_package(
            actor=self.admin_user,
            name=f"Salida Desafío 3 Cupos {uuid.uuid4().hex[:5]}",
            destination_ids=[1, 3],
            start_date="2027-06-01",
            end_date="2027-06-07",
            total_slots=3,
        )
        dep_id = pkg.departures[0].id
        assert dep_id is not None

        # 1. Ana reserves for 2 passengers -> Confirmed, 1 slot remains
        res_ana = self.reservation_service.create_reservation(
            actor=self.client_ana,
            departure_id=dep_id,
            passengers_data=[
                {"full_name": "Ana Martínez", "document_id": "18.111.222-3"},
                {"full_name": "Luis Martínez", "document_id": "19.333.444-5"},
            ],
        )
        self.assertEqual(res_ana.passenger_count, 2)
        dep_after_ana = self.package_service.get_departure_detail(dep_id)
        assert dep_after_ana is not None
        self.assertEqual(dep_after_ana.available_slots, 1)
        self.assertEqual(dep_after_ana.status, "open")

        # 2. Pedro requests 2 passengers -> Rejected, 1 slot still remains
        with self.assertRaises(ValueError):
            self.reservation_service.create_reservation(
                actor=self.client_pedro,
                departure_id=dep_id,
                passengers_data=[
                    {"full_name": "Pedro Gómez", "document_id": "17.222.333-4"},
                    {"full_name": "María López", "document_id": "17.444.555-6"},
                ],
            )
        dep_after_pedro = self.package_service.get_departure_detail(dep_id)
        assert dep_after_pedro is not None
        self.assertEqual(dep_after_pedro.available_slots, 1)

        # Pedro cannot view or cancel Ana's reservation
        assert res_ana.id is not None
        with self.assertRaises(PermissionDeniedError):
            self.reservation_service.get_reservation_detail(self.client_pedro, res_ana.id)
        with self.assertRaises(PermissionDeniedError):
            self.reservation_service.cancel_reservation(self.client_pedro, res_ana.id)

        # 3. Sofia requests 1 passenger -> Confirmed, 0 slots remain, departure becomes 'closed'
        res_sofia = self.reservation_service.create_reservation(
            actor=sofia,
            departure_id=dep_id,
            passengers_data=[{"full_name": "Sofía Rojas", "document_id": "20.555.666-7"}],
        )
        self.assertEqual(res_sofia.passenger_count, 1)
        dep_closed = self.package_service.get_departure_detail(dep_id)
        assert dep_closed is not None
        self.assertEqual(dep_closed.available_slots, 0)
        self.assertEqual(dep_closed.status, "closed")

        # Cancelling Sofia's reservation restores 1 slot and reopens departure
        assert res_sofia.id is not None
        self.assertTrue(self.reservation_service.cancel_reservation(sofia, res_sofia.id))
        dep_reopened = self.package_service.get_departure_detail(dep_id)
        assert dep_reopened is not None
        self.assertEqual(dep_reopened.available_slots, 1)
        self.assertEqual(dep_reopened.status, "open")

    # ==========================================================================
    # 7. HISTORICAL IMMUTABILITY, STAGE TRACKING & FILTERED REPORTS
    # ==========================================================================
    def test_08_historical_snapshot_and_full_stage_tracking_flow(self) -> None:
        """
        Verifies the complete 4-step Sprint 3 demonstration:
        1. Admin prepares package & departure.
        2. Client confirms multi-passenger reservation.
        3. Destination later changes cost & retires, yet reservation keeps contracted snapshot.
        4. Admin updates stages -> passenger & reservation statuses synchronize, and reports filter accurately.
        """
        assert self.admin_user is not None
        assert self.client_ana is not None

        d_a = self.destination_service.create_destination(
            self.admin_user, f"La Serena {uuid.uuid4().hex[:5]}", "Chile", 110000.0
        )
        d_b = self.destination_service.create_destination(
            self.admin_user, f"Valle del Elqui {uuid.uuid4().hex[:5]}", "Chile", 130000.0
        )
        assert d_a.id is not None and d_b.id is not None

        pkg = self.package_service.create_package(
            actor=self.admin_user,
            name=f"Ruta Astronómica {uuid.uuid4().hex[:5]}",
            destination_ids=[d_a.id, d_b.id],
            start_date="2027-07-10",
            end_date="2027-07-14",
            departure_price=240000.0,
            total_slots=4,
        )
        assert pkg.id is not None
        dep_id = pkg.departures[0].id
        assert dep_id is not None

        res = self.reservation_service.create_reservation(
            actor=self.client_ana,
            departure_id=dep_id,
            passengers_data=[{"full_name": "Ana Martínez", "document_id": "18.111.222-3"}],
        )
        assert res.id is not None
        original_itinerary = res.itinerary_snapshot
        self.assertEqual(res.unit_price_snapshot, 240000.0)
        self.assertEqual(len(res.progress_records), 2)

        # Later: modify destination cost and retire second destination
        self.destination_service.update_destination(
            self.admin_user, d_a.id, d_a.name, "Chile", 300000.0
        )
        self.destination_service.retire_destination(self.admin_user, d_b.id)

        # Historical snapshot remains intact after simulated restart
        recovered = ReservationService().get_reservation_detail(self.client_ana, res.id)
        self.assertEqual(recovered.unit_price_snapshot, 240000.0)
        self.assertEqual(recovered.total_paid, 240000.0)
        self.assertEqual(recovered.itinerary_snapshot, original_itinerary)

        # Admin updates Stage 1 to 'in_progress' -> passenger becomes 'traveling', reservation 'in_progress'
        stage1_id = recovered.progress_records[0].id
        stage2_id = recovered.progress_records[1].id
        assert stage1_id is not None and stage2_id is not None

        self.trip_progress_service.update_stage_progress(
            self.admin_user, stage1_id, "in_progress", "Arribo a La Serena."
        )
        mid_res = self.reservation_service.get_reservation_detail(self.client_ana, res.id)
        self.assertEqual(mid_res.status, "in_progress")
        self.assertEqual(mid_res.passengers[0].travel_status, "traveling")

        # Agency filtered report finds the 'traveling' passenger for this package & period
        traveling_report = self.trip_progress_service.query_passengers_report(
            actor=self.admin_user,
            package_id=pkg.id,
            date_from="2027-07-01",
            date_to="2027-07-31",
            travel_status="traveling",
        )
        self.assertEqual(len(traveling_report), 1)
        self.assertEqual(traveling_report[0]["passenger_name"], "Ana Martínez")

        # Admin completes both stages -> passenger & reservation transition to 'completed'
        self.trip_progress_service.update_stage_progress(
            self.admin_user, stage1_id, "completed", "Tour costero finalizado."
        )
        self.trip_progress_service.update_stage_progress(
            self.admin_user, stage2_id, "completed", "Observatorio astronómico finalizado."
        )
        final_res = self.reservation_service.get_reservation_detail(self.client_ana, res.id)
        self.assertEqual(final_res.status, "completed")
        self.assertEqual(final_res.passengers[0].travel_status, "completed")
        self.assertEqual(final_res.responsible_user_id, self.admin_user.id)

    # ==========================================================================
    # 8. PRESENTATION LAYER DECOUPLING & NUMERIC PARSER FIX
    # ==========================================================================
    def test_09_presentation_controller_and_numeric_parser(self) -> None:
        """Verifies presentation decoupling and decimal vs thousands parsing."""
        app = ConsoleApplication()
        self.assertIsNotNone(app.auth_service)
        self.assertIsNotNone(app.destination_service)
        self.assertIsNotNone(app.package_service)
        self.assertIsNotNone(app.reservation_service)
        self.assertIsNotNone(app.trip_progress_service)
        self.assertIsNone(app.current_user)

        self.assertAlmostEqual(parse_numeric_amount("150000"), 150000.0)
        self.assertAlmostEqual(parse_numeric_amount("150000.50"), 150000.50)
        self.assertAlmostEqual(parse_numeric_amount("150000,50"), 150000.50)
        self.assertAlmostEqual(parse_numeric_amount("$150.000"), 150000.0)
        self.assertAlmostEqual(parse_numeric_amount("$1.250.000,75"), 1250000.75)


if __name__ == "__main__":
    unittest.main()
