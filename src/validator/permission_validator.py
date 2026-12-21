
from config.settings import settings


class PermissionValidator:

    PERMISSION_MAP = {
        "SELECT": "ALLOW_SELECT",
        "SHOW": "ALLOW_SHOW",
        "INSERT": "ALLOW_INSERT",
        "UPDATE": "ALLOW_UPDATE",
        "DELETE": "ALLOW_DELETE",
        "CREATE": "ALLOW_CREATE",
        "ALTER": "ALLOW_ALTER",
        "DROP": "ALLOW_DROP",
        "TRUNCATE": "ALLOW_TRUNCATE",
        "GRANT": "ALLOW_GRANT",
        "REVOKE": "ALLOW_REVOKE",
    }

    DESTRUCTIVE_OPERATIONS = {"DROP", "TRUNCATE"}

    @classmethod
    def validate(cls, query_type: str) -> bool:

        query_type = query_type.upper().strip()

        if not settings.ENABLE_QUERY_EXECUTION:
            raise PermissionError("SQL execution is disabled.")

        permission_name = cls.PERMISSION_MAP.get(query_type)

        if permission_name is None:
            raise PermissionError(
                f"Unsupported SQL operation: {query_type}"
            )

        is_allowed = getattr(settings, permission_name, False)

        if not is_allowed:
            raise PermissionError(
                f"Permission denied for operation: {query_type}"
            )

        if query_type in cls.DESTRUCTIVE_OPERATIONS:
            raise PermissionError(
                f"{query_type} requires explicit confirmation "
                "before execution."
            )

        return True
