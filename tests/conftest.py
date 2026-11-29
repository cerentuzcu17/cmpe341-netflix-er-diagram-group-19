
import os
import threading
import time
import uuid
from pathlib import Path

import psycopg
import pytest
from psycopg.conninfo import make_conninfo

ROOT = Path(__file__).resolve().parents[1]
ADMIN_URL = os.getenv("TEST_DATABASE_URL", "")
TEMPLATE = "netflix_test_template"


def url_for(database: str) -> str:
    return make_conninfo(ADMIN_URL, dbname=database)


def load_sql(conn: psycopg.Connection, filename: str) -> None:
    conn.execute((ROOT / "database" / filename).read_text(encoding="utf-8"))


# Create a template database with the schema and sample data.
@pytest.fixture(scope="session")
def template_database():
    if not ADMIN_URL:
        pytest.skip("TEST_DATABASE_URL is not set")

    with psycopg.connect(ADMIN_URL, autocommit=True) as admin:
        admin.execute(f"DROP DATABASE IF EXISTS {TEMPLATE} WITH (FORCE)")
        admin.execute(f"CREATE DATABASE {TEMPLATE} ENCODING 'UTF8' TEMPLATE template0")

    with psycopg.connect(url_for(TEMPLATE), autocommit=True) as conn:
        load_sql(conn, "01_schema.sql")
        load_sql(conn, "02_seed.sql")

    yield TEMPLATE

    with psycopg.connect(ADMIN_URL, autocommit=True) as admin:
        admin.execute(f"DROP DATABASE IF EXISTS {TEMPLATE} WITH (FORCE)")


# Each test uses a separate copy of the database.
@pytest.fixture
def database_url(template_database):
    name = f"netflix_test_{uuid.uuid4().hex[:12]}"

    with psycopg.connect(ADMIN_URL, autocommit=True) as admin:
        admin.execute(f"CREATE DATABASE {name} TEMPLATE {template_database}")

    yield url_for(name)

    with psycopg.connect(ADMIN_URL, autocommit=True) as admin:
        admin.execute(f"DROP DATABASE IF EXISTS {name} WITH (FORCE)")


@pytest.fixture
def db(database_url):
    with psycopg.connect(database_url) as conn:
        yield conn


@pytest.fixture
def connect(database_url):
    opened = []

    def open_connection():
        conn = psycopg.connect(database_url)
        opened.append(conn)
        return conn

    yield open_connection

    for conn in opened:
        conn.close()


def scalar(conn, query, params=None):
    return conn.execute(query, params).fetchone()[0]


# Execute statements in a separate thread for concurrency tests.
class Concurrent:
    def __init__(self, conn: psycopg.Connection, query: str, params=None):
        self.conn = conn
        self.error: Exception | None = None
        self.thread = threading.Thread(target=self._run, args=(query, params))
        self.thread.start()

    def _run(self, query, params):
        try:
            self.conn.execute(query, params)
            self.conn.commit()
        except psycopg.Error as exc:
            self.error = exc
            self.conn.rollback()

    def wait_until_blocked(self, monitor: psycopg.Connection, timeout: float = 5.0) -> None:
        pid = self.conn.info.backend_pid
        deadline = time.monotonic() + timeout

        while time.monotonic() < deadline:
            if scalar(monitor, "SELECT cardinality(pg_blocking_pids(%s)) > 0", (pid,)):
                return
            if not self.thread.is_alive():
                raise AssertionError("statement finished without waiting for a lock")
            time.sleep(0.02)

        raise AssertionError("statement did not wait for a lock")

    def finish(self, timeout: float = 10.0) -> Exception | None:
        self.thread.join(timeout)
        assert not self.thread.is_alive(), "statement did not finish"
        return self.error
