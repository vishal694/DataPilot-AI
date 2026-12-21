
import time

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from database.connection import engine
from config.settings import settings
from validator.query_type_validator import QueryTypeValidator
from validator.permission_validator import PermissionValidator


class SQLExecutionEngine:

    def __init__(self):
        self.engine = engine

    def execute(self, sql: str):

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
                raise PermissionError("SQL execution is disabled.")

            if not sql or not sql.strip():
                raise ValueError("SQL query cannot be empty.")

            # Identify SQL operation
            query_type = QueryTypeValidator.identify(sql)
            result_data["query_type"] = query_type

            # Check operation permissions
            PermissionValidator.validate(query_type)

            # Execute inside a transaction
            with self.engine.begin() as connection:

                result = connection.execute(text(sql))

                if query_type == "SELECT":
                    result_data["columns"] = list(result.keys())

                    rows = result.fetchmany(
                        settings.MAX_RESULT_ROWS
                    )

                    result_data["rows"] = [
                        list(row) for row in rows
                    ]

                    result_data["row_count"] = len(rows)

                elif query_type in {
                    "INSERT", "UPDATE", "DELETE"
                }:
                    result_data["affected_rows"] = (
                        result.rowcount
                    )

                    result_data["row_count"] = (
                        result.rowcount
                    )

                else:
                    raise PermissionError(
                        f"{query_type} is not supported "
                        "by this execution engine yet."
                    )

                result.close()

            result_data["success"] = True

        except (
            SQLAlchemyError,
            PermissionError,
            ValueError
        ) as error:

            result_data["error"] = str(error)

        except Exception as error:

            result_data["error"] = (
                f"Unexpected execution error: {error}"
            )

        finally:

            result_data["execution_time_ms"] = round(
                (time.perf_counter() - start_time) * 1000,
                2
            )

        return result_data
