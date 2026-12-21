from typing import TypedDict, Any


class AgentState(TypedDict, total=False):

    question: str

    intent: Any
    operation: str

    policy_error: str

    schema_context: str

    clarification: Any
    clarification_answer: str
    final_question: str

    generated_sql: str
    explanation: str
    attempts: int
    validation_error: str

    confirmation_status: str

    results: dict
    execution_error: str

    status: str
    error: str