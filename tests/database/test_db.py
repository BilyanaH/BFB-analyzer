from types import SimpleNamespace
from unittest.mock import patch

import pytest
from sqlalchemy.exc import OperationalError

from src.database.db import Db
from src.exceptions.db_exceptions import DatabaseConnectionError, SqlExecutionError


@pytest.fixture(autouse=True)
def db_env(monkeypatch):
    monkeypatch.setenv("DB_HOST", "localhost")
    monkeypatch.setenv("DB_PORT", "5432")
    monkeypatch.setenv("DB_USER", "user")
    monkeypatch.setenv("DB_PASSWORD", "password")
    monkeypatch.setenv("DB_NAME", "bfb")
    monkeypatch.setenv("DB_MAX_ROWS", "10")


@pytest.fixture
def engine():
    with patch("src.database.db.create_engine") as create_engine:
        yield create_engine.return_value


def db_error():
    return OperationalError("SELECT 1", {}, Exception("db error"))


def test_missing_credentials_raises(monkeypatch):
    monkeypatch.delenv("DB_HOST")

    with pytest.raises(DatabaseConnectionError):
        Db()


def test_connection_failure_raises(engine):
    engine.connect.side_effect = db_error()

    with pytest.raises(DatabaseConnectionError):
        Db()


def test_execute_query_returns_rows_as_dicts(engine):
    conn = engine.connect.return_value.__enter__.return_value
    result = conn.execute.return_value
    result.fetchmany.return_value = [SimpleNamespace(_mapping={"ticker": "SFA"})]

    rows = Db().execute_query(
        "SELECT ticker FROM companies WHERE ticker = :t", {"t": "SFA"}
    )

    assert rows == [{"ticker": "SFA"}]
    assert conn.execute.call_args.args[1] == {"t": "SFA"}
    result.fetchmany.assert_called_once_with(10)


def test_execute_query_failure_raises(engine):
    db = Db()
    engine.connect.return_value.__enter__.return_value.execute.side_effect = db_error()

    with pytest.raises(SqlExecutionError):
        db.execute_query("SELECT 1")
