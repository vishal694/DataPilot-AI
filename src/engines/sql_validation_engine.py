
#Never trust generated SQL directly.
#We'll use SQLGlot to parse the SQL and restrict execution to a single SELECT statement.
import sqlglot
from sqlglot import exp

from config.settings import settings


class SQLValidationEngine:

    def validate(self, sql):

        try:

            statements = sqlglot.parse(
                sql,
                read="postgres"
            )

            if len(statements) != 1:
                return False, None, "Only one SQL statement is allowed"

            expression = statements[0]

            if not isinstance(
                expression,
                (exp.Select, exp.Union)
            ):
                return False, None, "Only SELECT queries are allowed"

            # Ensure there are no write operations
            forbidden = (
                exp.Insert,
                exp.Update,
                exp.Delete,
                exp.Create,
                exp.Drop,
                exp.Alter,
                exp.Merge,
            )

            for node in expression.walk():

                if isinstance(node, forbidden):
                    return False, None, "Unsafe SQL operation"

            # Enforce maximum result limit
            limit = expression.args.get("limit")

            if limit is None:
                expression = expression.limit(
                    settings.MAX_RESULT_ROWS
                )
            else:
                try:
                    requested_limit = int(
                        limit.expression.this
                    )

                    if requested_limit > settings.MAX_RESULT_ROWS:
                        expression = expression.limit(
                            settings.MAX_RESULT_ROWS
                        )

                except (TypeError, ValueError, AttributeError):
                    return False, None, "Invalid SQL LIMIT"

            normalized_sql = expression.sql(
                dialect="postgres"
            )

            return True, normalized_sql, None

        except Exception as error:

            return False, None, str(error)