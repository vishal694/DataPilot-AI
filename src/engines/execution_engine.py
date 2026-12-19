from sqlalchemy import text

from config.settings import settings
from database.connection import engine


class SQLExecutionEngine:

    def execute(self, sql):

        try:

            with engine.connect() as connection:

                with connection.begin():

                    # Enforce read-only transaction
                    connection.execute(
                        text("SET TRANSACTION READ ONLY")
                    )

                    connection.execute(
                        text(
                            "SELECT set_config("
                            "'statement_timeout', :timeout, true)"
                        ),
                        {
                            "timeout": (
                                f"{settings.QUERY_TIMEOUT_SECONDS}s"
                            )
                        }
                    )

                    result = connection.execute(
                        text(sql)
                    )

                    rows = result.mappings().fetchmany(
                        settings.MAX_RESULT_ROWS
                    )

                    return {
                        "success": True,
                        "columns": list(result.keys()),
                        "rows": [
                            dict(row) for row in rows
                        ],
                        "row_count": len(rows)
                    }

        except Exception as error:

            return {
                "success": False,
                "error": str(error)
            }