import logging

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from database.connection import engine

logger = logging.getLogger(__name__)


class TransactionHistory:

    TABLE_NAME = "datapilot_transaction_history"

    def __init__(self):
        self.engine = engine
        self.create_table()

    def create_table(self):
        """Create the transaction history table if it does not exist."""

        query = f"""
        CREATE TABLE IF NOT EXISTS {self.TABLE_NAME} (
            id BIGINT AUTO_INCREMENT PRIMARY KEY,
            thread_id VARCHAR(100),
            user_request TEXT,
            operation VARCHAR(30),
            generated_sql TEXT,
            execution_status VARCHAR(20) NOT NULL,
            execution_error TEXT,
            affected_rows BIGINT DEFAULT 0,
            execution_time_ms DECIMAL(12, 2) DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_thread_id (thread_id),
            INDEX idx_created_at (created_at)
        ) ENGINE=InnoDB
        """

        try:
            with self.engine.begin() as connection:
                connection.execute(text(query))

        except SQLAlchemyError:
            logger.exception("Unable to create transaction history table.")
            raise

    def save_transaction(
        self,
        thread_id,
        user_request,
        operation,
        generated_sql,
        execution_status,
        execution_error=None,
        affected_rows=0,
        execution_time_ms=0
    ):
        """Save one SQL execution attempt."""

        query = text(f"""
            INSERT INTO {self.TABLE_NAME} (
                thread_id,
                user_request,
                operation,
                generated_sql,
                execution_status,
                execution_error,
                affected_rows,
                execution_time_ms
            )
            VALUES (
                :thread_id,
                :user_request,
                :operation,
                :generated_sql,
                :execution_status,
                :execution_error,
                :affected_rows,
                :execution_time_ms
            )
        """)

        try:
            with self.engine.begin() as connection:
                result = connection.execute(
                    query,
                    {
                        "thread_id": thread_id,
                        "user_request": user_request,
                        "operation": operation,
                        "generated_sql": generated_sql,
                        "execution_status": execution_status,
                        "execution_error": execution_error,
                        "affected_rows": affected_rows,
                        "execution_time_ms": execution_time_ms
                    }
                )

                return result.lastrowid

        except SQLAlchemyError:
            logger.exception("Failed to save transaction history.")
            return None

    def get_recent_transactions(self, limit=20):
        """Return the most recent SQL execution attempts."""

        query = text(f"""
            SELECT *
            FROM {self.TABLE_NAME}
            ORDER BY created_at DESC, id DESC
            LIMIT :limit
        """)

        with self.engine.connect() as connection:
            result = connection.execute(query, {"limit": limit})
            return [dict(row) for row in result.mappings().all()]

    def get_thread_history(self, thread_id, limit=50):
        """Return execution history for one conversation thread."""

        query = text(f"""
            SELECT *
            FROM {self.TABLE_NAME}
            WHERE thread_id = :thread_id
            ORDER BY created_at DESC, id DESC
            LIMIT :limit
        """)

        with self.engine.connect() as connection:
            result = connection.execute(
                query,
                {
                    "thread_id": thread_id,
                    "limit": limit
                }
            )
            return [dict(row) for row in result.mappings().all()]

    def get_failed_transactions(self, limit=20):
        """Return recent failed SQL execution attempts."""

        query = text(f"""
            SELECT *
            FROM {self.TABLE_NAME}
            WHERE execution_status = 'FAILED'
            ORDER BY created_at DESC, id DESC
            LIMIT :limit
        """)

        with self.engine.connect() as connection:
            result = connection.execute(query, {"limit": limit})
            return [dict(row) for row in result.mappings().all()]