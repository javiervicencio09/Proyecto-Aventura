"""
Pruebas Automatizadas de la Arquitectura por Capas.
Verifica la Capa de Persistencia, Capa de Lógica de Negocio y Capa de Presentación.
"""
import os
import sys
import unittest
import uuid
from pathlib import Path

# Agregar raíz del proyecto al path
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from src.persistencia.conexion import abrir_conexion, cerrar_conexion, obtener_motor, marcador_sql
from src.persistencia.base_datos import inicializar_base_datos, poblar_datos_semilla
from src.persistencia.daos.usuario_dao import UsuarioDAO
from src.persistencia.daos.destino_dao import DestinoDAO
from src.persistencia.daos.paquete_dao import PaqueteDAO
from src.persistencia.daos.reserva_dao import ReservaDAO

from src.logica_negocio.seguridad import (
    hashear_password,
    verificar_password,
    validar_fortaleza_password,
    validar_formato_email
)
from src.logica_negocio.modelos.usuario import Usuario
from src.logica_negocio.modelos.destino import Destino
from src.logica_negocio.modelos.paquete import Paquete
from src.logica_negocio.modelos.reserva import Reserva

from src.logica_negocio.servicios.auth_servicio import AuthServicio
from src.logica_negocio.servicios.destino_servicio import DestinoServicio
from src.logica_negocio.servicios.paquete_servicio import PaqueteServicio
from src.logica_negocio.servicios.reserva_servicio import ReservaServicio
from src.presentacion.menu_principal import AplicacionConsola


class TestArquitecturaPorCapas(unittest.TestCase):
    """Conjunto de pruebas integrales para validar las 3 capas del sistema."""

    @classmethod
    def setUpClass(cls):
        """Inicializa la base de datos y datos semilla antes de las pruebas."""
        inicializar_base_datos()
        poblar_datos_semilla()

    # ==========================================================================
    # 1. PRUEBAS DE LA CAPA DE PERSISTENCIA
    # ==========================================================================
    def test_01_persistencia_conexion_exitosa(self):
        """Verifica que la conexión a la base de datos se abra y cierre correctamente."""
        conn = abrir_conexion()
        self.assertIsNotNone(conn, "La conexión a la base de datos no debe ser None")
        cerrar_conexion(conn)

    def test_02_persistencia_tablas_creadas(self):
        """Verifica que las tablas del modelo existan en la base de datos."""
        conn = abrir_conexion()
        cursor = conn.cursor()
        motor = obtener_motor()

        if motor == "sqlite":
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tablas = [row[0] for row in cursor.fetchall()]
        else:
            cursor.execute("SHOW TABLES;")
            tablas = [list(row.values())[0] for row in cursor.fetchall()]

        cursor.close()
        cerrar_conexion(conn)

        tablas_esperadas = ["users", "destinations", "packages", "package_destinations", "reservations"]
        for tabla in tablas_esperadas:
            self.assertIn(tabla, tablas, f"La tabla '{tabla}' debe existir en la base de datos.")

    def test_03_persistencia_daos_crud(self):
        """Verifica que los DAOs ejecuten operaciones parametrizadas correctamente."""
        # DestinoDAO
        nuevo_id = DestinoDAO.crear("Destino de Prueba DAO", 150000.0, 1)
        self.assertGreater(nuevo_id, 0)

        encontrado = DestinoDAO.buscar_por_id(nuevo_id)
        self.assertIsNotNone(encontrado)
        self.assertEqual(encontrado["name"], "Destino de Prueba DAO")

        actualizado = DestinoDAO.actualizar(nuevo_id, "Destino Modificado DAO", 175000.0, 1)
        self.assertTrue(actualizado)

        desactivado = DestinoDAO.eliminar_logico(nuevo_id)
        self.assertTrue(desactivado)

    # ==========================================================================
    # 2. PRUEBAS DE LA CAPA DE LÓGICA DE NEGOCIO
    # ==========================================================================
    def test_04_negocio_seguridad_hashing(self):
        """Verifica que el algoritmo PBKDF2-HMAC-SHA256 hashee y verifique contraseñas con sal única."""
        password_plano = "ClaveUltraSegura123!"
        hash_1 = hashear_password(password_plano)
        hash_2 = hashear_password(password_plano)

        # Dos hashes de la misma clave deben ser distintos debido a la sal criptográfica aleatoria
        self.assertNotEqual(hash_1, hash_2, "Dos hashes deben tener diferentes sales criptográficas.")

        # Ambas deben verificarse correctamente
        self.assertTrue(verificar_password(password_plano, hash_1))
        self.assertTrue(verificar_password(password_plano, hash_2))
        self.assertFalse(verificar_password("ClaveErronea", hash_1))

    def test_05_negocio_validacion_modelos_poo(self):
        """Verifica que las entidades del dominio hagan cumplir las reglas de negocio."""
        # Destino con costo negativo debe fallar
        with self.assertRaises(ValueError):
            Destino(name="Destino Ilegal", base_cost=-500)

        # Paquete con fecha término menor a inicio debe fallar
        with self.assertRaises(ValueError):
            Paquete(
                name="Paquete Fechas Malas",
                start_date="2026-12-10",
                end_date="2026-12-01",
                total_cost=200000,
                available_slots=10
            )

        # Usuario con correo inválido debe fallar
        with self.assertRaises(ValueError):
            Usuario(
                full_name="Pedro Perez",
                email="correo-sin-arroba",
                password_hash="hash_dummy"
            )

    def test_06_negocio_servicios_flujo_completo(self):
        """Verifica el flujo de negocio: registro, creación de paquete y reserva con control de cupos."""
        auth_srv = AuthServicio()
        paquete_srv = PaqueteServicio()
        reserva_srv = ReservaServicio()
        destino_srv = DestinoServicio()

        # 1. Registrar usuario con correo único para permitir múltiples ejecuciones
        email_test = f"turista_{uuid.uuid4().hex[:8]}@aventura.cl"
        usuario = auth_srv.registrar_usuario("Turista Automatizado", email_test, "Turista2026!", role="cliente")
        self.assertIsNotNone(usuario.id)

        # 2. Autenticar
        auth_user = auth_srv.autenticar(email_test, "Turista2026!")
        self.assertIsNotNone(auth_user)
        self.assertEqual(auth_user.email, email_test)

        # 3. Crear destino y paquete con 2 cupos
        dest = destino_srv.registrar_destino(
            f"Valle de la Luna {uuid.uuid4().hex[:6]}",
            100000.0,
            "Formaciones rocosas en Atacama."
        )
        paquete = paquete_srv.crear_paquete(
            name="Escapada Lunar Test",
            start_date="2026-12-15",
            end_date="2026-12-18",
            destination_ids=[dest.id],
            total_cost=120000.0,
            available_slots=2
        )
        self.assertIsNotNone(paquete.id)

        # 4. Realizar reserva 1 (cupos pasan de 2 a 1)
        reserva1 = reserva_srv.realizar_reserva(usuario.id, paquete.id)
        self.assertEqual(reserva1.status, "confirmada")

        paquete_actualizado = paquete_srv.obtener_detalle(paquete.id)
        self.assertEqual(paquete_actualizado.available_slots, 1)

        # 5. Cancelar reserva (cupo se restituye de 1 a 2)
        cancelada = reserva_srv.cancelar_reserva(reserva1.id)
        self.assertTrue(cancelada)

        paquete_restituido = paquete_srv.obtener_detalle(paquete.id)
        self.assertEqual(paquete_restituido.available_slots, 2)

    def test_07_negocio_crud_destinos_completo(self):
        """Verifica el CRUD completo de Destinos, validaciones, retiro lógico y bloqueo por uso."""
        destino_srv = DestinoServicio()
        paquete_srv = PaqueteServicio()

        # 1. CREATE + Descripción + Unicidad
        nombre_unico = f"Mendoza Cordillerana {uuid.uuid4().hex[:6]}"
        creado = destino_srv.registrar_destino(
            nombre_unico,
            210000.0,
            "Ruta del vino y vista al Aconcagua."
        )
        self.assertIsNotNone(creado.id)
        self.assertEqual(creado.description, "Ruta del vino y vista al Aconcagua.")

        # No permitir duplicados
        with self.assertRaises(ValueError):
            destino_srv.registrar_destino(nombre_unico.lower(), 200000.0)

        # 2. READ / Consultar y Buscar
        consultado = destino_srv.obtener_destino(creado.id)
        self.assertIsNotNone(consultado)
        self.assertEqual(consultado.name, nombre_unico)

        encontrados = destino_srv.buscar_destinos("Aconcagua")
        self.assertTrue(any(d.id == creado.id for d in encontrados))

        # 3. UPDATE / Modificar
        nuevo_nombre = f"Mendoza Premium {uuid.uuid4().hex[:6]}"
        ok_mod = destino_srv.modificar_destino(
            destino_id=creado.id,
            name=nuevo_nombre,
            base_cost=250000.0,
            is_active=1,
            description="Experiencia cordillerana completa."
        )
        self.assertTrue(ok_mod)

        # Verificar persistencia en nueva instancia de servicio (simula reinicio)
        reconsultado = DestinoServicio().obtener_destino(creado.id)
        self.assertEqual(reconsultado.name, nuevo_nombre)
        self.assertEqual(reconsultado.base_cost, 250000.0)
        self.assertEqual(reconsultado.description, "Experiencia cordillerana completa.")

        # 4. DELETE lógico / Retirar y Reactivar
        self.assertTrue(destino_srv.desactivar_destino(creado.id))
        self.assertFalse(destino_srv.obtener_destino(creado.id).activo)
        self.assertTrue(destino_srv.reactivar_destino(creado.id))
        self.assertTrue(destino_srv.obtener_destino(creado.id).activo)

        # 5. Política de eliminación física:
        # 5a. Si está asociado a un paquete, debe bloquear el borrado físico
        paquete = paquete_srv.crear_paquete(
            name=f"Paquete Test {uuid.uuid4().hex[:6]}",
            start_date="2026-12-20",
            end_date="2026-12-25",
            destination_ids=[creado.id],
            total_cost=260000.0,
            available_slots=5
        )
        self.assertIsNotNone(paquete.id)
        with self.assertRaises(ValueError):
            destino_srv.eliminar_destino(creado.id)

        # 5b. Un destino sin paquetes asociados sí puede eliminarse físicamente
        sin_uso = destino_srv.registrar_destino(f"Destino Temporal {uuid.uuid4().hex[:6]}", 95000.0)
        self.assertTrue(destino_srv.eliminar_destino(sin_uso.id))
        self.assertIsNone(destino_srv.obtener_destino(sin_uso.id))

    # ==========================================================================
    # 3. PRUEBAS DE LA CAPA DE PRESENTACIÓN
    # ==========================================================================
    def test_08_presentacion_inicializacion_controlador(self):
        """Verifica que el controlador de presentación se inicialice e integre los servicios."""
        app = AplicacionConsola()
        self.assertIsNotNone(app.auth_srv)
        self.assertIsNotNone(app.destino_srv)
        self.assertIsNotNone(app.paquete_srv)
        self.assertIsNotNone(app.reserva_srv)
        self.assertIsNone(app.usuario_actual)


if __name__ == "__main__":
    unittest.main()
