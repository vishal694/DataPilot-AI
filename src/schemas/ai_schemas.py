# Never rely on unstructured LLM responses for important application decisions.
from typing import Literal

from pydantic import BaseModel, Field

class IntentResult(BaseModel):

    intent: str = Field(
        description="Detected user intent"
    )

    entities: list[str] = Field(
        default_factory=list
    )

    filters: list[str] = Field(
        default_factory=list
    )

    aggregation: str | None = None

    explanation: str


class ClarificationResult(BaseModel):

    status: Literal[
        "ready",
        "clarification_required"
    ]

    question: str | None = None

    reason: str | None = None

    options: list[str] = Field(
        default_factory=list
    )

    normalized_request: str | None = None


class SQLGenerationResult(BaseModel):

    sql: str = Field(
        description="SELECT query"
    )

    explanation: str

    tables_used: list[str] = Field(
        default_factory=list
    )
