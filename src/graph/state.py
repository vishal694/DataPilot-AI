
from typing import TypedDict, Any


class AgentState(TypedDict, total=False):

    # Conversation information
    thread_id: str
    user_id: str
    conversation_history: list[dict[str, Any]]

    # Original request
    question: str
    original_question: str

    # Intent Engine
    intent: Any
    operation: str

    # Schema Inspector
    schema_context: str

    # Clarification Engine
    clarification: Any
    clarification_answer: str
    clarification_required: bool
    final_question: str

    # SQL Generation Engine
    generated_sql: str
    explanation: str
    tables_used: list[str]

    # SQL Validation Engine
    validation_error: str | None

    # Confirmation
    confirmation_required: bool
    confirmation_status: str

    # SQL Execution Engine
    results: Any
    execution_error: str | None

    # Transaction History
    transaction_id: int | None

    # Workflow control
    attempts: int
    policy_error: str | None
    status: str
    error: str | None
