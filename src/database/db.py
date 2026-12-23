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
    """Database connection for executing parameterized queries and capping the size of
    their result sets."""

    def __init__(self):
        """Initialize the connection by loading credentials from environment variables."""
        self.host = os.getenv("DB_HOST")
        self.port = os.getenv("DB_PORT")
        self.user = os.getenv("DB_USER")
        self.password = os.getenv("DB_PASSWORD")
        self.database = os.getenv("DB_NAME")
        self.max_rows = int(os.getenv("DB_MAX_ROWS", "1000"))

        if (
            not self.host
            or not self.port
            or not self.user
            or not self.password
            or not self.database
        ):
            raise DatabaseConnectionError(
                "Missing required database credentials",
                "DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME must be set",
            )

        connection_url = URL.create(
            "postgresql+psycopg",
            username=self.user,
            password=self.password,
            host=self.host,
            port=int(self.port),
            database=self.database,
        )
        self.engine = create_engine(connection_url, pool_pre_ping=True)
        try:
            with self.engine.connect():
                pass
        except SQLAlchemyError as e:
            logger.exception("Failed to connect to database")
            raise DatabaseConnectionError(
                "Failed to connect to database", details=str(e)
            ) from e

    def execute_query(
        self, query: str, params: dict[str, Any] | None = None
    ) -> list[dict]:
        """Execute a query with bind parameters (e.g. :ticker) and return at
        most max_rows rows.

        Args:
            query: SQL query with named placeholders.
            params: Values for the placeholders.

        Raises:
            SqlExecutionError: If the query fails.
        """
        try:
            with self.engine.connect() as conn:
                result = conn.execute(text(query), params or {})
                rows = [dict(row._mapping) for row in result.fetchmany(self.max_rows)]
        except SQLAlchemyError as e:
            logger.exception("Query execution failed: %s", query)
            raise SqlExecutionError(
                "SQL execution failed", details=str(e)
            ) from e

        logger.info("Executed query, returned %d row(s)", len(rows))
        return rows
