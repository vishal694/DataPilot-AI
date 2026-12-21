
import sqlglot
from sqlglot import exp

from config.settings import settings
from validator.permission_validator import PermissionValidator
from database.dialect_manager import DialectManager


class SQLValidationEngine:

    def validate(self, sql: str):

        try:
            # 1. Validate input
            if not sql or not sql.strip():
                return False, None, "SQL query cannot be empty."

            # 2. Get configured database dialect
            dialect = DialectManager.get_dialect()

            # 3. Parse SQL
            statements = sqlglot.parse(
                sql,
                read=dialect
            )

            # 4. Allow only one SQL statement
            statements = [
                statement for statement in statements
                if statement is not None
            ]

            if len(statements) != 1:
                return False, None, "Only one SQL statement is allowed."

            expression = statements[0]

            # 5. Allow only SELECT and UNION
            if not isinstance(expression, (exp.Select, exp.Union)):
                return False, None, "Only SELECT queries are allowed."

            # 6. Block unsafe operations inside the SQL AST
            forbidden_names = (
                "Insert",
                "Update",
                "Delete",
                "Create",
                "Drop",
                "Alter",
                "Merge",
                "TruncateTable",
                "Into",
                "Lock",
                "Command",
                "Call",
            )

            forbidden = tuple(
                node_class
                for name in forbidden_names
                if (node_class := getattr(exp, name, None)) is not None
            )

            for node in expression.walk():
                if isinstance(node, forbidden):
                    return False, None, "Unsafe SQL operation detected."

            # 7. Check SELECT permission
            PermissionValidator.validate("SELECT")

            # 8. Enforce maximum result limit
            max_rows = settings.MAX_RESULT_ROWS

            if max_rows <= 0:
                return False, None, "MAX_RESULT_ROWS must be greater than zero."

            limit = expression.args.get("limit")

            if limit is None:
                expression = expression.limit(max_rows)

            else:
                limit_expression = limit.expression

                if not isinstance(limit_expression, exp.Literal):
                    return False, None, "Invalid SQL LIMIT."

                if limit_expression.is_string:
                    return False, None, "Invalid SQL LIMIT."

                try:
                    requested_limit = int(limit_expression.this)

                    if requested_limit < 0:
                        return False, None, "LIMIT cannot be negative."

                    if requested_limit > max_rows:
                        expression = expression.limit(max_rows)

                except (TypeError, ValueError):
                    return False, None, "Invalid SQL LIMIT."

            # 9. Generate normalized SQL in configured dialect
            normalized_sql = expression.sql(
                dialect=dialect
            )

            return True, normalized_sql, None

        except PermissionError as error:
            return False, None, str(error)

        except Exception as error:
            return False, None, f"SQL validation failed: {error}"
