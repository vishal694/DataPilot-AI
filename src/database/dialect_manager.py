from config.settings import settings

class DialectManager:

    SUPPORTED_DIALECTS = {
        "mysql": "mysql"
    }

    @classmethod
    def get_dialect(cls) -> str:

        dialect = settings.SQL_DIALECT.lower()

        if dialect not in cls.SUPPORTED_DIALECTS:
            raise ValueError(
                f"Unsupported SQL dialect: {dialect}"
            )

        return cls.SUPPORTED_DIALECTS[dialect]

    @classmethod
    def get_dialect_instructions(cls) -> str:

        dialect = cls.get_dialect()

        instructions = {
            "mysql": """
                Generate MySQL 8 compatible SQL.

                Use MySQL syntax for:
                - LIMIT and OFFSET
                - AUTO_INCREMENT
                - JSON functions
                - Date and time functions
                - String functions
                - JOIN operations
                - CTEs and window functions

                Do not generate PostgreSQL-specific syntax,
                including set_config(), ILIKE, or JSONB.
            """
        }

        return instructions[dialect]
