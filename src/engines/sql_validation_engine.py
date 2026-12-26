
import sqlglot
from sqlglot import exp
from sqlglot.errors import ParseError

from config.settings import settings
from validator.permission_validator import PermissionValidator
from database.dialect_manager import DialectManager

# use this engine to validate SQL queries before execution, ensuring they adhere to safety and permission rules.
class SQLValidationEngine:

    OPERATION_CLASSES = {
        "SELECT": ("Select", "Union", "Intersect", "Except"),
        "INSERT": ("Insert",),
        "UPDATE": ("Update",),
        "DELETE": ("Delete",),
        "CREATE": ("Create",),
        "ALTER": ("Alter",),
        "DROP": ("Drop",),
        "TRUNCATE": ("TruncateTable",),
        "SHOW": ("Show", "Describe"),
    }

    FORBIDDEN_NODES = (
        "Command",
        "Transaction",
        "Commit",
        "Rollback",
        "Grant",
        "Revoke",
        "Call",
        "Lock",
        "Into",
    )

    def _identify_operation(self, expression):
        """Identify SQL operation using its AST root."""

        for operation, class_names in self.OPERATION_CLASSES.items():

            for class_name in class_names:

                node_class = getattr(exp, class_name, None)

                if (
                    node_class is not None
                    and isinstance(expression, node_class)
                ):
                    return operation

        raise ValueError(
            f"Unsupported SQL operation: {expression.key}"
        )

    def _validate_single_statement(self, sql, dialect):
        """Allow exactly one SQL statement."""

        statements = sqlglot.parse(
            sql,
            read=dialect
        )

        statements = [
            statement
            for statement in statements
            if statement is not None
        ]

        if len(statements) != 1:
            raise ValueError(
                "Only one SQL statement is allowed."
            )

        return statements[0]

    def _validate_dangerous_nodes(self, expression):
        """Reject unsupported or dangerous AST constructs."""

        forbidden_classes = tuple(
            node_class
            for name in self.FORBIDDEN_NODES
            if (node_class := getattr(exp, name, None)) is not None
        )

        for node in expression.walk():

            if isinstance(node, forbidden_classes):
                raise ValueError(
                    f"Unsafe SQL construct detected: {node.key}"
                )

    def _validate_select(self, expression):
        """Enforce maximum SELECT result rows."""

        max_rows = settings.MAX_RESULT_ROWS

        if max_rows <= 0:
            raise ValueError(
                "MAX_RESULT_ROWS must be greater than zero."
            )

        limit = expression.args.get("limit")

        if limit is None:
            return expression.limit(max_rows)

        limit_expression = limit.expression

        if not isinstance(limit_expression, exp.Literal):
            raise ValueError("Invalid SQL LIMIT.")

        if limit_expression.is_string:
            raise ValueError("Invalid SQL LIMIT.")

        try:
            requested_limit = int(limit_expression.this)

        except (TypeError, ValueError):
            raise ValueError("Invalid SQL LIMIT.")

        if requested_limit < 0:
            raise ValueError("LIMIT cannot be negative.")

        if requested_limit > max_rows:
            expression = expression.limit(max_rows)

        return expression

    def _validate_update(self, expression):
        """Require WHERE for UPDATE."""

        if expression.args.get("where") is None:
            raise ValueError(
                "UPDATE requires a WHERE condition."
            )

        return expression

    def _validate_delete(self, expression):
        """Require WHERE for DELETE."""

        if expression.args.get("where") is None:
            raise ValueError(
                "DELETE requires a WHERE condition."
            )

        return expression

    def validate(self, sql: str):
        """Validate SQL and return normalized SQL."""

        try:

            if not isinstance(sql, str) or not sql.strip():
                raise ValueError(
                    "SQL query cannot be empty."
                )

            dialect = DialectManager.get_dialect()

            # 1. Parse one statement.
            expression = self._validate_single_statement(
                sql,
                dialect
            )

            # 2. Identify operation.
            operation = self._identify_operation(expression)

            # 3. Check operation permission.
            PermissionValidator.validate(operation)

            # 4. Reject dangerous constructs.
            self._validate_dangerous_nodes(expression)

            # 5. Apply operation-specific validation.
            if operation == "SELECT":
                expression = self._validate_select(expression)

            elif operation == "UPDATE":
                expression = self._validate_update(expression)

            elif operation == "DELETE":
                expression = self._validate_delete(expression)

            # 6. Normalize SQL.
            normalized_sql = expression.sql(
                dialect=dialect
            )

            return True, normalized_sql, None

        except PermissionError as error:

            return False, None, str(error)

        except (ValueError, ParseError) as error:

            return False, None, str(error)

        except Exception as error:

            return (
                False,
                None,
                f"SQL validation failed: {error}"
            )
