
import sqlglot
from sqlglot.errors import ParseError

from database.dialect_manager import DialectManager


class QueryTypeValidator:

    QUERY_TYPE_MAP = {
        "select": "SELECT",
        "union": "SELECT",
        "intersect": "SELECT",
        "except": "SELECT",

        "insert": "INSERT",
        "update": "UPDATE",
        "delete": "DELETE",

        "create": "CREATE",
        "alter": "ALTER",
        "drop": "DROP",
        "truncate": "TRUNCATE",

        "show": "SHOW",
        "describe": "SHOW",
    }

    SUPPORTED_OPERATIONS = {
        "SELECT",
        "SHOW",
        "INSERT",
        "UPDATE",
        "DELETE",
        "CREATE",
        "ALTER",
        "DROP",
        "TRUNCATE",
    }

    @classmethod
    def identify(cls, sql: str) -> str:
        """Identify and validate a single SQL operation."""

        if not isinstance(sql, str) or not sql.strip():
            raise ValueError("SQL query cannot be empty.")

        try:
            dialect = DialectManager.get_dialect()

            statements = sqlglot.parse(
                sql,
                read=dialect
            )

        except ParseError as exc:
            raise ValueError(
                f"Invalid SQL syntax: {exc}"
            ) from exc

        statements = [
            statement
            for statement in statements
            if statement is not None
        ]

        if len(statements) != 1:
            raise ValueError(
                "Only one SQL statement is allowed."
            )

        statement = statements[0]

        query_key = statement.key.lower()

        query_type = cls.QUERY_TYPE_MAP.get(query_key)

        if query_type is None:
            raise ValueError(
                f"Unsupported SQL operation: {query_key}"
            )

        if query_type not in cls.SUPPORTED_OPERATIONS:
            raise ValueError(
                f"SQL operation is not supported: {query_type}"
            )

        return query_type
