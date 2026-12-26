
import logging
import time

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from database.connection import engine
from database.transaction_history import TransactionHistory
from config.settings import settings
from validator.query_type_validator import QueryTypeValidator
from validator.permission_validator import PermissionValidator


logger = logging.getLogger(__name__)

# use this engine to execute SQL queries against the database, handling read, DML, and DDL operations.
class SQLExecutionEngine:

    READ_OPERATIONS = {"SELECT", "SHOW"}

    DML_OPERATIONS = {"INSERT", "UPDATE", "DELETE"}

    DDL_OPERATIONS = {"CREATE", "ALTER", "DROP", "TRUNCATE"}

    SUPPORTED_OPERATIONS = (
        READ_OPERATIONS | DML_OPERATIONS | DDL_OPERATIONS
    )

    def __init__(self):
        self.engine = engine

        try:
            self.history = TransactionHistory()
        except SQLAlchemyError:
            logger.exception(
                "Transaction history is unavailable. "
                "SQL execution can continue without history logging."
            )
            self.history = None

    def execute(
        self,
        sql: str,
        thread_id=None,
        user_request=None,
        confirmed=False
    ):

        start_time = time.perf_counter()

        result_data = {
            "success": False,
            "query_type": None,
            "columns": [],
            "rows": [],
            "row_count": 0,
            "affected_rows": 0,
            "execution_time_ms": 0,
            "error": None
        }

        try:

            if not settings.ENABLE_QUERY_EXECUTION:
                raise PermissionError(
                    "SQL execution is disabled."
                )

            if not sql or not sql.strip():
                raise ValueError(
                    "SQL query cannot be empty."
                )

            # Identify operation
            query_type = QueryTypeValidator.identify(sql)

            result_data["query_type"] = query_type

            # Check supported operations
            if query_type not in self.SUPPORTED_OPERATIONS:
                raise PermissionError(
                    f"{query_type} is not supported."
                )

            # Check operation permissions
            PermissionValidator.validate(query_type)

            # Enforce explicit human confirmation
            if PermissionValidator.requires_confirmation(query_type):

                if confirmed is not True:
                    raise PermissionError(
                        f"{query_type} requires explicit human confirmation."
                    )

            # Execute SQL
            with self.engine.begin() as connection:

                result = connection.execute(text(sql))

                if query_type in self.READ_OPERATIONS:

                    result_data["columns"] = list(result.keys())

                    rows = result.mappings().fetchmany(
                        settings.MAX_RESULT_ROWS
                    )

                    result_data["rows"] = [
                        dict(row) for row in rows
                    ]

                    result_data["row_count"] = len(rows)

                elif query_type in self.DML_OPERATIONS:

                    affected_rows = result.rowcount or 0

                    result_data["affected_rows"] = affected_rows
                    result_data["row_count"] = affected_rows

                elif query_type in self.DDL_OPERATIONS:

                    result_data["affected_rows"] = 0
                    result_data["row_count"] = 0

                result.close()

            result_data["success"] = True

        except (
            SQLAlchemyError,
            PermissionError,
            ValueError
        ) as error:

            result_data["error"] = str(error)

        except Exception as error:

            logger.exception(
                "Unexpected SQL execution error."
            )

            result_data["error"] = (
                f"Unexpected execution error: {error}"
            )

        finally:

            result_data["execution_time_ms"] = round(
                (time.perf_counter() - start_time) * 1000,
                2
            )

            # Transaction history
            if self.history is not None:

                try:

                    self.history.save_transaction(
                        thread_id=thread_id,
                        user_request=user_request,
                        operation=result_data["query_type"],
                        generated_sql=sql,
                        execution_status=(
                            "SUCCESS"
                            if result_data["success"]
                            else "FAILED"
                        ),
                        execution_error=result_data["error"],
                        affected_rows=result_data["affected_rows"],
                        execution_time_ms=result_data["execution_time_ms"]
                    )

                except Exception:

                    logger.exception(
                        "Transaction history logging failed."
                    )

        return result_data
