
import time

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from database.connection import engine
from config.settings import settings


class SQLExecutionEngine:

    def __init__(self):
        self.engine = engine

    def execute(self, sql: str):

        start_time = time.perf_counter()

        result_data = {
            "success": False,
            "query_type": "SELECT",
            "columns": [],
            "rows": [],
            "row_count": 0,
            "execution_time_ms": 0,
            "error": None
        }

        connection = None

        try:
            # 1. Check execution configuration
            if not settings.ENABLE_QUERY_EXECUTION:
                raise PermissionError("SQL execution is disabled.")

            if not sql or not sql.strip():
                raise ValueError("SQL query cannot be empty.")

            # 2. Open database connection
            connection = self.engine.connect()

            # 3. Execute validated SELECT SQL
            result = connection.execute(text(sql))

            # 4. Read column names
            result_data["columns"] = list(result.keys())

            # 5. Fetch maximum permitted rows
            rows = result.fetchmany(settings.MAX_RESULT_ROWS)

            result_data["rows"] = [
                list(row) for row in rows
            ]

            result_data["row_count"] = len(rows)
            result_data["success"] = True

            result.close()

        except (SQLAlchemyError, PermissionError, ValueError) as error:

            result_data["error"] = str(error)

        except Exception as error:

            result_data["error"] = f"Unexpected execution error: {error}"

        finally:

            if connection is not None:
                connection.close()

            result_data["execution_time_ms"] = round(
                (time.perf_counter() - start_time) * 1000,
                2
            )

        return result_data
