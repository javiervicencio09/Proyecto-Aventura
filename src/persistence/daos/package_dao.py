from typing import Any, Dict, List, Optional
from ..connection import (
    DATABASE_ERRORS,
    close_connection,
    open_connection,
    sql_placeholder,
)

class PackageDAO:
    """Parameterized access for 'packages', 'package_destinations', and 'package_departures'."""

    @staticmethod
    def create_package(
        name: str,
        base_price: float,
        destination_ids: List[int],
        description: str = "",
        is_active: bool = True,
        initial_departure: Optional[Dict[str, Any]] = None,
    ) -> int:
        """
        Creates a package, its ordered itinerary stops, and optionally its first
        scheduled departure within a single atomic transaction.
        """
        ph = sql_placeholder()
        conn = open_connection()
        cursor = conn.cursor()
        try:
            sql_pkg = f"""
                INSERT INTO packages (name, description, base_price, is_active)
                VALUES ({ph}, {ph}, {ph}, {ph})
            """
            cursor.execute(
                sql_pkg,
                (name.strip(), (description or "").strip(), float(base_price), 1 if is_active else 0),
            )
            package_id = int(cursor.lastrowid)

            sql_stop = f"""
                INSERT INTO package_destinations (package_id, destination_id, visit_order)
                VALUES ({ph}, {ph}, {ph})
            """
            for order, dest_id in enumerate(destination_ids, start=1):
                cursor.execute(sql_stop, (package_id, int(dest_id), order))

            if initial_departure is not None:
                total_slots = int(initial_departure["total_slots"])
                avail_slots = int(initial_departure.get("available_slots", total_slots))
                status = "open" if avail_slots > 0 else "closed"
                sql_dep = f"""
                    INSERT INTO package_departures (
                        package_id, start_date, end_date, price, total_slots, available_slots, status
                    )
                    VALUES ({ph}, {ph}, {ph}, {ph}, {ph}, {ph}, {ph})
                """
                cursor.execute(
                    sql_dep,
                    (
                        package_id,
                        initial_departure["start_date"],
                        initial_departure["end_date"],
                        float(initial_departure["price"]),
                        total_slots,
                        avail_slots,
                        status,
                    ),
                )

            conn.commit()
            return package_id
        except DATABASE_ERRORS as exc:
            conn.rollback()
            raise RuntimeError(f"Error de base de datos al registrar paquete turístico: {exc}")
        finally:
            cursor.close()
            close_connection(conn)

    @staticmethod
    def create_departure(
        package_id: int,
        start_date: str,
        end_date: str,
        price: float,
        total_slots: int,
        available_slots: Optional[int] = None,
        status: str = "open",
    ) -> int:
        ph = sql_placeholder()
        slots_avail = int(total_slots if available_slots is None else available_slots)
        effective_status = "closed" if (status == "open" and slots_avail == 0) else status.strip().lower()
        sql = f"""
            INSERT INTO package_departures (
                package_id, start_date, end_date, price, total_slots, available_slots, status
            )
            VALUES ({ph}, {ph}, {ph}, {ph}, {ph}, {ph}, {ph})
        """
        conn = open_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                sql,
                (
                    int(package_id),
                    start_date.strip(),
                    end_date.strip(),
                    float(price),
                    int(total_slots),
                    slots_avail,
                    effective_status,
                ),
            )
            departure_id = int(cursor.lastrowid)

            cursor.execute(
                f"SELECT id FROM package_destinations WHERE package_id = {ph} ORDER BY visit_order ASC",
                (int(package_id),),
            )
            stop_rows = cursor.fetchall()
            for stop_row in stop_rows:
                stop_id = stop_row["id"] if isinstance(stop_row, dict) else stop_row[0]
                cursor.execute(
                    f"""
                    INSERT INTO departure_stages (departure_id, package_destination_id, stage_status, notes)
                    VALUES ({ph}, {ph}, 'pending', '')
                    """,
                    (departure_id, int(stop_id)),
                )

            conn.commit()
            return departure_id
        except DATABASE_ERRORS as exc:
            conn.rollback()
            raise RuntimeError(f"Error al programar salida del paquete: {exc}")
        finally:
            cursor.close()
            close_connection(conn)

    @staticmethod
    def _fetch_stops_for_package(cursor: Any, package_id: int) -> List[Dict[str, Any]]:
        ph = sql_placeholder()
        sql = f"""
            SELECT pd.id AS stop_id,
                   pd.package_id,
                   pd.destination_id,
                   pd.visit_order,
                   d.name AS destination_name,
                   d.country AS destination_country,
                   d.description AS destination_description,
                   d.base_cost,
                   d.is_active AS is_destination_active
            FROM package_destinations pd
            INNER JOIN destinations d ON pd.destination_id = d.id
            WHERE pd.package_id = {ph}
            ORDER BY pd.visit_order ASC
        """
        cursor.execute(sql, (int(package_id),))
        return [dict(row) for row in cursor.fetchall()]

    @staticmethod
    def _fetch_departures_for_package(cursor: Any, package_id: int) -> List[Dict[str, Any]]:
        ph = sql_placeholder()
        sql = f"""
            SELECT * FROM package_departures
            WHERE package_id = {ph}
            ORDER BY start_date ASC, id ASC
        """
        cursor.execute(sql, (int(package_id),))
        return [dict(row) for row in cursor.fetchall()]

    @staticmethod
    def find_by_id(package_id: int) -> Optional[Dict[str, Any]]:
        ph = sql_placeholder()
        conn = open_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(f"SELECT * FROM packages WHERE id = {ph} LIMIT 1", (int(package_id),))
            row = cursor.fetchone()
            if not row:
                return None
            pkg = dict(row)
            pkg["stops"] = PackageDAO._fetch_stops_for_package(cursor, package_id)
            pkg["departures"] = PackageDAO._fetch_departures_for_package(cursor, package_id)
            return pkg
        finally:
            cursor.close()
            close_connection(conn)

    @staticmethod
    def list_all(only_active: bool = False) -> List[Dict[str, Any]]:
        where_clause = "WHERE is_active = 1" if only_active else ""
        conn = open_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(f"SELECT * FROM packages {where_clause} ORDER BY id ASC")
            packages = [dict(row) for row in cursor.fetchall()]
            for pkg in packages:
                pkg["stops"] = PackageDAO._fetch_stops_for_package(cursor, pkg["id"])
                pkg["departures"] = PackageDAO._fetch_departures_for_package(cursor, pkg["id"])
            return packages
        finally:
            cursor.close()
            close_connection(conn)

    @staticmethod
    def find_departure_by_id(departure_id: int) -> Optional[Dict[str, Any]]:
        ph = sql_placeholder()
        conn = open_connection()
        cursor = conn.cursor()
        try:
            sql = f"""
                SELECT dep.*,
                       p.name AS package_name,
                       p.description AS package_description,
                       p.base_price,
                       p.is_active AS package_is_active
                FROM package_departures dep
                INNER JOIN packages p ON dep.package_id = p.id
                WHERE dep.id = {ph}
                LIMIT 1
            """
            cursor.execute(sql, (int(departure_id),))
            row = cursor.fetchone()
            if not row:
                return None
            dep = dict(row)
            dep["stops"] = PackageDAO._fetch_stops_for_package(cursor, dep["package_id"])
            return dep
        finally:
            cursor.close()
            close_connection(conn)

    @staticmethod
    def list_departures(
        package_id: Optional[int] = None,
        only_available: bool = False,
    ) -> List[Dict[str, Any]]:
        ph = sql_placeholder()
        filters = []
        params: List[Any] = []

        if package_id is not None:
            filters.append(f"dep.package_id = {ph}")
            params.append(int(package_id))
        if only_available:
            filters.append("dep.status = 'open' AND dep.available_slots > 0 AND p.is_active = 1")

        where_sql = ("WHERE " + " AND ".join(filters)) if filters else ""
        sql = f"""
            SELECT dep.*,
                   p.name AS package_name,
                   p.description AS package_description,
                   p.is_active AS package_is_active
            FROM package_departures dep
            INNER JOIN packages p ON dep.package_id = p.id
            {where_sql}
            ORDER BY dep.start_date ASC, dep.id ASC
        """
        conn = open_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(sql, tuple(params))
            departures = [dict(row) for row in cursor.fetchall()]
            stops_cache: Dict[int, str] = {}
            for dep in departures:
                pid = dep["package_id"]
                if pid not in stops_cache:
                    stops = PackageDAO._fetch_stops_for_package(cursor, pid)
                    stops_cache[pid] = " -> ".join(
                        f"{s['visit_order']}. {s['destination_name']}" for s in stops
                    )
                dep["itinerary_summary"] = stops_cache[pid]
            return departures
        finally:
            cursor.close()
            close_connection(conn)
