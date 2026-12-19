import os
from dotenv import load_dotenv

load_dotenv()


class Settings:

    OPENROUTER_API_KEY = os.getenv(
        "OPENROUTER_API_KEY"
    )

    OPENROUTER_MODEL_DEFAULT = os.getenv(
        "OPENROUTER_MODEL_DEFAULT"
    )

    DATABASE_URL = os.getenv("DATABASE_URL")

    MAX_SQL_RETRIES = int(
        os.getenv("MAX_SQL_RETRIES", 3)
    )

    MAX_RESULT_ROWS = int(
        os.getenv("MAX_RESULT_ROWS", 100)
    )

    QUERY_TIMEOUT_SECONDS = int(
        os.getenv("QUERY_TIMEOUT_SECONDS", 15)
    )

    # OpenRouter model configurations 
    @staticmethod 
    def model_for(role: str):

        model = os.getenv(
            f"OPENROUTER_MODEL_{role.upper()}"
        )

        return model or Settings.OPENROUTER_MODEL_DEFAULT


settings = Settings()