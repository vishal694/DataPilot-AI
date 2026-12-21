
import sqlglot
from sqlglot.errors import ParseError


class QueryTypeValidator:

    QUERY_TYPE_MAP = {
        "select": "SELECT",
        "insert": "INSERT",
        "update": "UPDATE",
        "delete": "DELETE",
        "create": "CREATE",
        "alter": "ALTER",
        "drop": "DROP",
        "truncate": "TRUNCATE",
        "truncatetable": "TRUNCATE",
        "show": "SHOW",
        "describe": "SHOW",
        "use": "USE",
        "grant": "GRANT",
        "revoke": "REVOKE",
        "commit": "COMMIT",
        "rollback": "ROLLBACK",
        "savepoint": "SAVEPOINT",
        "merge": "MERGE",
        "replace": "REPLACE",
        "command": "COMMAND",
        "call": "CALL",
        "explain": "EXPLAIN",
    }

    @classmethod
    def identify(cls, sql: str) -> str:

        if not sql or not sql.strip():
            raise ValueError("SQL query cannot be empty.")

        try:
            statements = sqlglot.parse(
                sql,
                read="mysql"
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

            statement = statements[0]

            query_key = statement.key.lower()

            query_type = cls.QUERY_TYPE_MAP.get(query_key)

            if not query_type:
                raise ValueError(
                    f"Unsupported SQL operation: {query_key}"
                )

            return query_type

        except ParseError as exc:
            raise ValueError(
                f"Invalid MySQL SQL syntax: {exc}"
            ) from exc
