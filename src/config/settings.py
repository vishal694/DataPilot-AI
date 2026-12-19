
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):

    OPENROUTER_API_KEY: str

    # Model configuration
    OPENROUTER_MODEL_DEFAULT: str
    OPENROUTER_MODEL_INTENT: str | None = None
    OPENROUTER_MODEL_CLARIFICATION: str | None = None
    OPENROUTER_MODEL_SQL: str | None = None
    OPENROUTER_MODEL_REPAIR: str | None = None

    # LangSmith
    LANGSMITH_TRACING: bool = False
    LANGSMITH_API_KEY: str = ""
    LANGSMITH_PROJECT: str = "text-to-sql-engine"

    # Database
    DATABASE_URL: str

    # Execution configuration
    MAX_SQL_RETRIES: int = 3
    MAX_RESULT_ROWS: int = 100
    QUERY_TIMEOUT_SECONDS: int = 15

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )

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
