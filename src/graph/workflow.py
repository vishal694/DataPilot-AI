
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import interrupt

from config.settings import settings
from graph.state import AgentState

from engines.intent_engine import IntentEngine
from engines.clarification_engine import ClarificationEngine
from engines.sql_generation_engine import SQLGenerationEngine
from engines.sql_validation_engine import SQLValidationEngine
from engines.execution_engine import SQLExecutionEngine

from database.schema_inspector import SchemaInspector
from validator.query_type_validator import QueryTypeValidator


# Operations supported by the workflow.
SUPPORTED_OPERATIONS = {
    "SELECT",
    "SHOW",
    "INSERT",
    "UPDATE",
    "DELETE",
    "CREATE",
    "ALTER",
    "DROP",
    "TRUNCATE",
}

# Schema-changing operations require human approval.
CONFIRMATION_REQUIRED = {
    "CREATE",
    "ALTER",
    "DROP",
    "TRUNCATE",
}

# Application configuration for each SQL operation.
OPERATION_PERMISSIONS = {
    "SELECT": "ALLOW_SELECT",
    "SHOW": "ALLOW_SHOW",
    "INSERT": "ALLOW_INSERT",
    "UPDATE": "ALLOW_UPDATE",
    "DELETE": "ALLOW_DELETE",
    "CREATE": "ALLOW_CREATE",
    "ALTER": "ALLOW_ALTER",
    "DROP": "ALLOW_DROP",
    "TRUNCATE": "ALLOW_TRUNCATE",
}


def get_value(obj, key, default=None):
    """Read a field from either a dictionary or a Pydantic model."""
    if isinstance(obj, dict):
        return obj.get(key, default)

    return getattr(obj, key, default)


def build_workflow():

    # Initialize engines
    intent_engine = IntentEngine()
    clarification_engine = ClarificationEngine()
    sql_engine = SQLGenerationEngine()
    validation_engine = SQLValidationEngine()
    execution_engine = SQLExecutionEngine()
    schema_inspector = SchemaInspector()

    # --------------------------------------------------
    # NODE 1: Intent understanding
    # --------------------------------------------------

    def intent_node(state: AgentState):

        intent = intent_engine.analyze(
            state["question"]
        )

        return {
            "intent": intent,
            "attempts": 0,
            "validation_error": None,
            "execution_error": None,
            "error": None,
            "status": "processing",
        }

    # --------------------------------------------------
    # NODE 2: Operation policy validation
    # --------------------------------------------------

    def operation_policy_node(state: AgentState):

        intent = state["intent"]

        intent_type = get_value(intent, "intent", "")
        operation = get_value(intent, "operation", "UNKNOWN")

        operation = str(operation).upper().strip()

        if intent_type not in {"SQL_QUERY", "SCHEMA_QUERY"}:
            return {
                "operation": operation,
                "policy_error": (
                    "The request does not represent a supported "
                    "database operation."
                ),
            }

        if operation not in SUPPORTED_OPERATIONS:
            return {
                "operation": operation,
                "policy_error": (
                    f"Unsupported SQL operation: {operation}"
                ),
            }

        if not settings.ENABLE_QUERY_EXECUTION:
            return {
                "operation": operation,
                "policy_error": "SQL execution is disabled.",
            }

        permission_name = OPERATION_PERMISSIONS[operation]

        if not getattr(settings, permission_name, False):
            return {
                "operation": operation,
                "policy_error": (
                    f"Permission denied for operation: {operation}"
                ),
            }

        return {
            "operation": operation,
            "policy_error": None,
        }

    # --------------------------------------------------
    # NODE 3: Database schema discovery
    # --------------------------------------------------

    def schema_node(state: AgentState):

        schema = schema_inspector.get_schema()

        return {
            "schema_context": schema
        }

    # --------------------------------------------------
    # NODE 4: Clarification analysis
    # --------------------------------------------------

    def clarification_analysis_node(state: AgentState):

        clarification = clarification_engine.analyze(
            state["question"],
            state["intent"],
            state["schema_context"]
        )

        return {
            "clarification": clarification
        }

    # --------------------------------------------------
    # NODE 5: Ask user for clarification
    # --------------------------------------------------

    def clarification_node(state: AgentState):

        clarification = state["clarification"]

        answer = interrupt({
            "type": "clarification",
            "question": get_value(
                clarification, "question", ""
            ),
            "reason": get_value(
                clarification, "reason", ""
            ),
            "options": get_value(
                clarification, "options", []
            ),
        })

        final_question = (
            state["question"]
            + "\nUser clarification: "
            + str(answer)
        )

        return {
            "clarification_answer": str(answer),
            "final_question": final_question,
        }

    # --------------------------------------------------
    # NODE 6: SQL generation
    # --------------------------------------------------

    def sql_generation_node(state: AgentState):

        generated = sql_engine.generate(
            question=(
                state.get("final_question")
                or state["question"]
            ),
            schema=state["schema_context"],
            intent=state["intent"],
            clarification_answer=state.get(
                "clarification_answer"
            ),
            validation_error=state.get(
                "validation_error"
            ),
        )

        return {
            "generated_sql": generated.sql,
            "explanation": generated.explanation,
            "attempts": state.get("attempts", 0) + 1,
            "validation_error": None,
        }

    # --------------------------------------------------
    # NODE 7: SQL validation
    # --------------------------------------------------

    def validation_node(state: AgentState):

        generated_sql = state["generated_sql"]

        expected_operation = state["operation"]

        try:
            actual_operation = QueryTypeValidator.identify(
                generated_sql
            )

            if actual_operation != expected_operation:
                return {
                    "validation_error": (
                        f"Requested operation is "
                        f"{expected_operation}, but generated SQL "
                        f"is {actual_operation}."
                    )
                }

            valid, normalized_sql, error = (
                validation_engine.validate(generated_sql)
            )

            if not valid:
                return {
                    "validation_error": error
                }

            return {
                "generated_sql": normalized_sql,
                "validation_error": None,
            }

        except Exception as error:
            return {
                "validation_error": str(error)
            }

    # --------------------------------------------------
    # NODE 8: Human confirmation
    # --------------------------------------------------

    def confirmation_node(state: AgentState):

        operation = state["operation"]

        answer = interrupt({
            "type": "sql_confirmation",
            "operation": operation,
            "sql": state["generated_sql"],
            "explanation": state.get("explanation"),
            "message": (
                f"You are about to execute {operation}. "
                "Review the SQL carefully. Confirm only if "
                "you authorize this database change."
            ),
        })

        if isinstance(answer, dict):
            confirmed = answer.get("confirmed") is True
        else:
            confirmed = (
                answer is True
                or (
                    isinstance(answer, str)
                    and answer.strip().lower()
                    in {"yes", "confirm", "approved"}
                )
            )

        return {
            "confirmation_status": (
                "approved" if confirmed else "rejected"
            )
        }

    # --------------------------------------------------
    # NODE 9: Execute SQL
    # --------------------------------------------------

    def execution_node(state: AgentState):

        result = execution_engine.execute(
            state["generated_sql"]
        )

        if not result.get("success", False):
            return {
                "results": result,
                "execution_error": result.get("error"),
                "status": "execution_failed",
            }

        return {
            "results": result,
            "execution_error": None,
            "status": "completed",
        }

    # --------------------------------------------------
    # NODE 10: Reject operation
    # --------------------------------------------------

    def reject_operation_node(state: AgentState):

        return {
            "status": "rejected",
            "error": state.get(
                "policy_error",
                "Operation was rejected."
            ),
        }

    # --------------------------------------------------
    # NODE 11: Reject unconfirmed operation
    # --------------------------------------------------

    def confirmation_rejected_node(state: AgentState):

        return {
            "status": "rejected",
            "error": (
                f"{state['operation']} operation was not "
                "executed because confirmation was not provided."
            ),
        }

    # --------------------------------------------------
    # NODE 12: Maximum retry reached
    # --------------------------------------------------

    def failure_node(state: AgentState):

        return {
            "status": "validation_failed",
            "error": (
                "Unable to generate valid SQL after "
                f"{state.get('attempts', 0)} attempts. "
                f"Last error: {state.get('validation_error')}"
            ),
        }

    # --------------------------------------------------
    # ROUTING FUNCTIONS
    # --------------------------------------------------

    def intent_router(state: AgentState):

        if state.get("policy_error"):
            return "reject"

        return "continue"

    def clarification_router(state: AgentState):

        clarification = state["clarification"]

        if (
            get_value(clarification, "status")
            == "clarification_required"
        ):
            return "ask_clarification"

        return "generate_sql"

    def validation_router(state: AgentState):

        if state.get("validation_error") is None:
            operation = state.get("operation")
            if operation in CONFIRMATION_REQUIRED:
                return "confirm"

            return "execute"

        if (
            state.get("attempts", 0)
            < settings.MAX_SQL_RETRIES
        ):
            return "retry"

        return "failure"

    def confirmation_router(state: AgentState):

        if state.get("confirmation_status") == "approved":
            return "execute"

        return "reject"

    # --------------------------------------------------
    # BUILD LANGGRAPH
    # --------------------------------------------------

    graph = StateGraph(AgentState)

    graph.add_node("intent", intent_node)
    graph.add_node("operation_policy", operation_policy_node)
    graph.add_node("schema", schema_node)
    graph.add_node(
        "clarification_analysis",
        clarification_analysis_node
    )
    graph.add_node("ask_clarification", clarification_node)
    graph.add_node("generate_sql", sql_generation_node)
    graph.add_node("validate_sql", validation_node)
    graph.add_node("confirm_sql", confirmation_node)
    graph.add_node("execute_sql", execution_node)
    graph.add_node("reject_operation", reject_operation_node)
    graph.add_node(
        "confirmation_rejected",
        confirmation_rejected_node
    )
    graph.add_node("failure", failure_node)

    # Entry
    graph.set_entry_point("intent")

    # Intent -> Policy
    graph.add_edge("intent", "operation_policy")

    # Policy routing
    graph.add_conditional_edges(
        "operation_policy",
        intent_router,
        {
            "continue": "schema",
            "reject": "reject_operation",
        }
    )

    # Schema -> Clarification
    graph.add_edge("schema", "clarification_analysis")

    graph.add_conditional_edges(
        "clarification_analysis",
        clarification_router,
        {
            "ask_clarification": "ask_clarification",
            "generate_sql": "generate_sql",
        }
    )

    graph.add_edge("ask_clarification", "generate_sql")

    # SQL generation -> Validation
    graph.add_edge("generate_sql", "validate_sql")

    # Validation routing
    graph.add_conditional_edges(
        "validate_sql",
        validation_router,
        {
            "confirm": "confirm_sql",
            "execute": "execute_sql",
            "retry": "generate_sql",
            "failure": "failure",
        }
    )

    # Confirmation routing
    graph.add_conditional_edges(
        "confirm_sql",
        confirmation_router,
        {
            "execute": "execute_sql",
            "reject": "confirmation_rejected",
        }
    )

    # Terminal nodes
    graph.add_edge("execute_sql", END)
    graph.add_edge("reject_operation", END)
    graph.add_edge("confirmation_rejected", END)
    graph.add_edge("failure", END)

    # Checkpointer for clarification and confirmation interrupts
    checkpointer = MemorySaver()

    return graph.compile(
        checkpointer=checkpointer
    )
