
from typing import Literal
from pydantic import BaseModel, Field


class IntentResult(BaseModel):

    intent: Literal[
        "SQL_QUERY",
        "SCHEMA_QUERY",
        "GENERAL_QUESTION"
    ]

    operation: Literal[
        "SELECT",
        "INSERT",
        "UPDATE",
        "DELETE",
        "CREATE",
        "ALTER",
        "DROP",
        "TRUNCATE",
        "SHOW",
        "UNKNOWN"
    ] = "UNKNOWN"

    entities: list[str] = Field(default_factory=list)

    filters: list[str] = Field(default_factory=list)

    aggregation: str | None = None

    confidence: float = Field(ge=0, le=1)

    explanation: str


class ClarificationResult(BaseModel):

    status: Literal[
        "ready",
        "clarification_required"
    ]

    question: str | None = None

    reason: str | None = None

    options: list[str] = Field(default_factory=list)

    normalized_request: str | None = None


class SQLGenerationResult(BaseModel):

    sql: str = Field(description="SELECT query")

    explanation: str

    tables_used: list[str] = Field(default_factory=list)
