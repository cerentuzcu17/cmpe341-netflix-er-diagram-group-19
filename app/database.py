import os
from contextlib import contextmanager

import psycopg
from psycopg import errors
from psycopg.rows import dict_row

DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql://netflix:netflix-demo@localhost:5432/netflix"
)


class DatabaseUnavailable(Exception):
    pass


def connect():
    try:
        return psycopg.connect(DATABASE_URL, row_factory=dict_row, connect_timeout=5)
    except psycopg.OperationalError as exc:
        raise DatabaseUnavailable("Could not connect to PostgreSQL.") from exc


def fetch_all(query, params=()):
    with connect() as conn:
        return conn.execute(query, params).fetchall()


def fetch_one(query, params=()):
    with connect() as conn:
        return conn.execute(query, params).fetchone()


def execute(query, params=()):
    with connect() as conn:
        return conn.execute(query, params).rowcount


@contextmanager
def transaction():
    with connect() as conn:
        yield conn


def is_available():
    try:
        with connect() as conn:
            conn.execute("SELECT 1")
        return True
    except DatabaseUnavailable:
        return False


WRITE_ERRORS = (psycopg.IntegrityError, psycopg.DataError, errors.RaiseException)


# Convert database errors into readable messages.
def constraint_error_message(exc, unique=None, foreign_key=None):
    if isinstance(exc, errors.UniqueViolation):
        return unique or "This record already exists."
    if isinstance(exc, errors.ForeignKeyViolation):
        return foreign_key or "This record is linked to other data, or refers to a record that does not exist."
    if isinstance(exc, (errors.CheckViolation, psycopg.DataError)):
        return "One of the values is outside the allowed range."
    if isinstance(exc, errors.NotNullViolation):
        return "A required field is missing."
    if isinstance(exc, errors.RaiseException) and exc.diag.message_primary:
        return exc.diag.message_primary
    return "The database rejected this change."