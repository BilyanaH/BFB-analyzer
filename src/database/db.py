from functools import lru_cache
import logging
import os
from typing import Any

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from src.exceptions.db_exceptions import DatabaseConnectionError, SqlExecutionError

load_dotenv()

logger = logging.getLogger(__name__)


class Db:
    """Database connection for executing parameterized queries."""

    def __init__(self):
        """Initialize the connection by loading credentials from environment variables."""
        self.engine = create_engine(
            self._load_config(), pool_pre_ping=True, hide_parameters=True
        )
        self._check_connection()

    @staticmethod
    @lru_cache(maxsize=1)
    def get_db() -> "Db":
        """Return the shared Db instance, creating it on first use."""
        return Db()

    @staticmethod
    def _load_config() -> URL:
        """Build the connection URL from the DB_* environment variables."""
        host = os.getenv("DB_HOST")
        port = os.getenv("DB_PORT")
        user = os.getenv("DB_USER")
        password = os.getenv("DB_PASSWORD")
        database = os.getenv("DB_NAME")

        if not host or not port or not user or not password or not database:
            raise DatabaseConnectionError(
                "Missing required database credentials",
                "DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME must be set",
            )

        try:
            port_number = int(port)
        except ValueError as e:
            raise DatabaseConnectionError(
                "Invalid database port", f"DB_PORT must be an integer, got {port!r}"
            ) from e

        return URL.create(
            "postgresql+psycopg",
            username=user,
            password=password,
            host=host,
            port=port_number,
            database=database,
        )

    def _check_connection(self) -> None:
        """Open one connection to fail fast if the database is unreachable."""
        try:
            with self.engine.connect():
                pass
        except SQLAlchemyError as e:
            logger.exception("Failed to connect to database")
            raise DatabaseConnectionError(
                "Failed to connect to database", details=str(e)
            ) from e

    def fetch_all(
        self, query: str, params: dict[str, Any] | None = None
    ) -> list[dict]:
        """Run a read-only query with bind parameters (e.g. :ticker) and return the rows.

        The connection is never committed, so any write is rolled back.

        Args:
            query: SQL query with named placeholders.
            params: Values for the placeholders.

        Raises:
            SqlExecutionError: If the query fails.
        """
        try:
            with self.engine.connect() as conn:
                result = conn.execute(text(query), params or {})
                rows = [dict(row._mapping) for row in result]
        except SQLAlchemyError as e:
            logger.exception("Query execution failed: %s", query)
            raise SqlExecutionError(
                "SQL execution failed", details=str(e)
            ) from e

        logger.info("Executed query, returned %d row(s)", len(rows))
        return rows

    def close(self) -> None:
        """Close all pooled connections."""
        self.engine.dispose()
