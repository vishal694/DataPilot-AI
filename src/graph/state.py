from typing import TypedDict, Any


class AgentState(TypedDict, total=False):

    question: str

    intent: Any

    schema_context: str

    clarification: Any

    clarification_answer: str

    final_question: str

    generated_sql: str

    explanation: str

    validation_error: str | None

    attempts: int

    results: Any

    error: str

    status: str