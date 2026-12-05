"""Exercise the real PostGIS schema and window transactions on an isolated test database."""

import json
import os
from datetime import date
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from psycopg import sql
from psycopg.rows import dict_row

from pipeline.ingest_311 import backfill_plan, run_ingest, start_run
from pipeline.seed_routing import seed_routes

pytestmark = pytest.mark.integration
ROOT = Path(__file__).resolve().parents[2]
START = date(2026, 10, 1)
END = date(2026, 10, 3)
SOURCE = {
    "source_row_count": 5,
    "latest_created": "2026-10-02T12:00:00Z",
    "latest_updated": "2026-10-02T15:00:00Z",
}


class FixtureSource:
    url = "https://phl.carto.com/api/v2/sql"

    def __init__(self, rows, fail_day=None):
        self.rows = rows
        self.fail_day = fail_day
        self.activity = {}

    def fetch_window(self, window, scope_start, scope_end):
        if window.day == self.fail_day:
            raise OSError("Synthetic interruption")
        return self.rows.get(window.day, [])


@pytest.fixture
def conn():
    dsn = os.environ.get("TEST_DATABASE_URL")
    if not dsn:
        pytest.skip("Set TEST_DATABASE_URL to run the PostGIS integration tests.")
    with psycopg.connect(dsn, autocommit=True, row_factory=dict_row) as connection:
        assert connection.info.dbname.endswith("_test")
        schema = sql.Identifier("fmb_" + uuid4().hex)
        connection.execute(sql.SQL("CREATE SCHEMA {}").format(schema))
        connection.execute(sql.SQL("SET search_path TO {}, public").format(schema))
        try:
            connection.execute((ROOT / "pipeline" / "schema.sql").read_text(), prepare=False)
            yield connection
        finally:
            connection.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(schema))


def sample_row(request_id=100, **updates):
    return {
        "service_request_id": request_id,
        "service_name": "Street Defect",
        "service_type": "Pothole Repair",
        "status": "Open",
        "requested_datetime": "2026-10-01T12:00:00Z",
        "updated_datetime": "2026-10-01T12:01:00Z",
        "zipcode": "19107",
        # City Hall courtyard entrance from Philadelphia's Register of Historic Places.
        "lat": 39.952257,
        "lon": -75.163341,
    } | updates


def ingest(conn, source, destination):
    run_id = start_run(conn, "backfill", source, backfill_plan(SOURCE, START, END, 0))
    return json.loads(run_ingest(conn, source, run_id, "backfill", destination).read_text())


def test_load_filter_spatial_point_and_idempotence(conn, tmp_path):
    source = FixtureSource(
        {
            START: [
                sample_row(1),
                sample_row(2, lat=None, lon=None),
                sample_row(3, service_name="Information Request", service_code="SR-IR01"),
                sample_row(4, requested_datetime="bad"),
                sample_row(5, lon=0),
            ]
        }
    )
    receipt = ingest(conn, source, tmp_path)
    assert receipt["totals"]["rows_fetched"] == 5
    assert receipt["totals"]["rows_inserted"] == 2
    assert receipt["totals"]["rows_skipped_info_requests"] == 1
    assert receipt["totals"]["rows_failed"] == 2
    assert receipt["database_scope"]["no_location"] == 1

    point = conn.execute(
        """
        SELECT ST_X(geom::geometry) AS lon, ST_Y(geom::geometry) AS lat
        FROM service_requests WHERE service_request_id = '1'
        """
    ).fetchone()
    assert point == {"lon": -75.163341, "lat": 39.952257}

    same = ingest(conn, source, tmp_path)
    assert same["totals"]["rows_inserted"] == same["totals"]["rows_updated"] == 0
    assert same["totals"]["rows_unchanged"] == 2
    assert same["database_scope"]["rows_in_scope"] == 2

    indexes = {
        row["indexname"]
        for row in conn.execute(
            """
            SELECT indexname FROM pg_indexes
            WHERE schemaname = current_schema() AND tablename = 'service_requests'
            """
        )
    }
    assert indexes >= {
        "idx_service_requests_geom",
        "idx_service_requests_service_zip",
        "idx_service_requests_requested",
        "idx_service_requests_closed",
    }


def test_resumed_run_and_stale_source_protection(conn, tmp_path):
    source = FixtureSource({START: [sample_row()]}, fail_day=date(2026, 10, 2))
    run_id = start_run(conn, "backfill", source, backfill_plan(SOURCE, START, END, 0))
    with pytest.raises(OSError, match="Synthetic interruption"):
        run_ingest(conn, source, run_id, "backfill", tmp_path)
    assert conn.execute("SELECT count(*) AS n FROM ingest_windows").fetchone()["n"] == 1

    completed = run_ingest(conn, FixtureSource({}), run_id, "backfill", tmp_path)
    assert json.loads(completed.read_text())["windows_committed"] == 2

    revised = sample_row(
        status="Closed",
        updated_datetime="2026-10-02T13:00:00Z",
        closed_datetime="2026-10-02T12:59:00Z",
    )
    updated = ingest(conn, FixtureSource({START: [revised]}), tmp_path)
    assert updated["totals"]["rows_inserted"] == 0
    assert updated["totals"]["rows_updated"] == 1
    unchanged = ingest(conn, FixtureSource({START: [sample_row()]}), tmp_path)
    assert unchanged["totals"]["rows_updated"] == 0
    assert conn.execute("SELECT status FROM service_requests").fetchone()["status"] == "Closed"


def test_provisional_routing_seeds_transactionally(conn):
    seed_routes(conn)
    seed_routes(conn)
    result = conn.execute(
        "SELECT category_id FROM routing WHERE service_name = 'Street Defect' AND in_scope"
    ).fetchall()
    assert result == [{"category_id": "pothole"}]
