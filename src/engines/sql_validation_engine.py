
import sqlglot
from sqlglot import exp
from sqlglot.errors import ParseError

from config.settings import settings
from validator.permission_validator import PermissionValidator
from database.dialect_manager import DialectManager


class SQLValidationEngine:

    # Supported SQL operations and their SQLGlot AST classes.
    OPERATION_CLASSES = {
        "SELECT": ("Select", "Union"),
        "INSERT": ("Insert",),
        "UPDATE": ("Update",),
        "DELETE": ("Delete",),
        "CREATE": ("Create",),
        "ALTER": ("Alter",),
        "DROP": ("Drop",),
        "TRUNCATE": ("TruncateTable",),
        "SHOW": ("Show",),
    }

    def _identify_operation(self, expression):

        for operation, class_names in self.OPERATION_CLASSES.items():

            for class_name in class_names:

                node_class = getattr(exp, class_name, None)

                if node_class is not None and isinstance(
                    expression, node_class
                ):
                    return operation

        raise ValueError(
            f"Unsupported SQL operation: {expression.key}"
        )

    def _validate_single_statement(self, sql, dialect):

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

        # Block operations that are not supported by this engine.
        forbidden_names = (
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

        forbidden_classes = tuple(
            node_class
            for name in forbidden_names
            if (node_class := getattr(exp, name, None)) is not None
        )

        for node in expression.walk():

            if isinstance(node, forbidden_classes):
                raise ValueError(
                    f"Unsafe SQL construct detected: {node.key}"
                )

    def _validate_select(self, expression):

        max_rows = settings.MAX_RESULT_ROWS

        if max_rows <= 0:
            raise ValueError(
                "MAX_RESULT_ROWS must be greater than zero."
            )

        limit = expression.args.get("limit")

        if limit is None:

            expression = expression.limit(max_rows)

        else:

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

        # Prevent accidental updates to every row.
        if expression.args.get("where") is None:
            raise ValueError(
                "UPDATE requires a WHERE condition."
            )

        return expression

    def _validate_delete(self, expression):

        # Prevent accidental deletion of every row.
        if expression.args.get("where") is None:
            raise ValueError(
                "DELETE requires a WHERE condition."
            )

        return expression

    def validate(self, sql: str):

        try:

            # 1. Validate input.
            if not sql or not sql.strip():
                return False, None, "SQL query cannot be empty."

            # 2. Get configured database dialect.
            dialect = DialectManager.get_dialect()

            # 3. Parse exactly one SQL statement.
            expression = self._validate_single_statement(
                sql,
                dialect
            )

            # 4. Identify the requested SQL operation.
            operation = self._identify_operation(expression)

            # 5. Check operation permission.
            PermissionValidator.validate(operation)

            # 6. Block unsupported dangerous constructs.
            self._validate_dangerous_nodes(expression)

            # 7. Apply operation-specific validation.
            if operation in {"SELECT"}:

                expression = self._validate_select(expression)

            elif operation == "UPDATE":

                expression = self._validate_update(expression)

            elif operation == "DELETE":

                expression = self._validate_delete(expression)

            # INSERT, CREATE, ALTER, DROP, TRUNCATE and SHOW
            # proceed after operation and permission validation.
            # Additional operation-specific safeguards belong
            # in the execution and permission layers.

            # 8. Normalize SQL using configured dialect.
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
