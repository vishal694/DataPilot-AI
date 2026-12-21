
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):

    model_config = SettingsConfigDict(
            env_file=BASE_DIR / ".env",
            env_file_encoding="utf-8",
            case_sensitive=True,
        extra="ignore"
    )

    OPENROUTER_API_KEY: str
    OPENROUTER_BASE_URL: str

    # Model configuration
    OPENROUTER_MODEL_DEFAULT: str
    OPENROUTER_MODEL_INTENT: str | None = None
    OPENROUTER_MODEL_CLARIFICATION: str | None = None
    OPENROUTER_MODEL_SQL: str | None = None
    OPENROUTER_MODEL_REPAIR: str | None = None
    OPENROUTER_VALIDATION_MODEL: str = "openrouter/free"

    # LangSmith
    LANGSMITH_TRACING: bool = False
    LANGSMITH_API_KEY: str = ""
    LANGSMITH_PROJECT: str = "text-to-sql-engine"

    # Database
    DATABASE_URL: str
    DATABASE_TYPE: str

    DB_POOL_SIZE: int = 5
    DB_MAX_OVERFLOW: int = 10
    DB_POOL_RECYCLE: int = 1800
    DB_POOL_PRE_PING: bool = True

    APP_NAME: str = "DataPilot AI"
    APP_ENV: str = "development"
    DEBUG: bool = False

    # Execution configuration
    MAX_SQL_RETRIES: int = 3
    MAX_RESULT_ROWS: int = 100
    QUERY_TIMEOUT_SECONDS: int = 15

    ENABLE_QUERY_EXECUTION: bool = True
    MAX_SQL_RETRIES: int = 3
    MAX_RESULT_ROWS: int = 100
    QUERY_TIMEOUT_SECONDS: int = 15
    ALLOW_MULTIPLE_STATEMENTS: bool = False

    ALLOW_SELECT: bool = True
    ALLOW_SHOW: bool = True
    ALLOW_INSERT: bool = True
    ALLOW_UPDATE: bool = True
    ALLOW_DELETE: bool = True

    ALLOW_CREATE: bool = True
    ALLOW_ALTER: bool = True
    ALLOW_DROP: bool = False
    ALLOW_TRUNCATE: bool = False

    ALLOW_GRANT: bool = False
    ALLOW_REVOKE: bool = False

    ENABLE_TRANSACTIONS: bool = True
    AUTO_COMMIT: bool = True
    ROLLBACK_ON_ERROR: bool = True

    SQL_DIALECT: str = "mysql"
    ENABLE_SQL_VALIDATION: bool = True
    ENABLE_SQL_REPAIR: bool = True
    ENABLE_SCHEMA_CONTEXT: bool = True
    SQL_GENERATION_TEMPERATURE: float = 0.0

    RESULT_FORMAT: str = "json"
    ENABLE_RESULT_SUMMARY: bool = True
    ENABLE_COLUMN_METADATA: bool = True


    def get_model(self, role: str) -> str:
        """Return model configured for the requested role."""

        role = role.upper()

        if role not in {
            "DEFAULT",
            "INTENT",
            "CLARIFICATION",
            "SQL",
            "REPAIR"
        }:
            raise ValueError(f"Unknown model role: {role}")

        return (
            getattr(self, f"OPENROUTER_MODEL_{role}", None)
            or self.OPENROUTER_MODEL_DEFAULT
        )


settings = Settings()
