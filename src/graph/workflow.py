# It controls:
# - Which engine runs first.
# - When clarification is required.
# - When to generate SQL.
# - When to retry SQL generation.
# - When to execute the query.
# - When to return the final result.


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


def build_workflow():

    intent_engine = IntentEngine()
    clarification_engine = ClarificationEngine()
    sql_engine = SQLGenerationEngine()
    validation_engine = SQLValidationEngine()
    execution_engine = SQLExecutionEngine()
    schema_inspector = SchemaInspector()

    # Node 1: Intent understanding
    def intent_node(state: AgentState):

        intent = intent_engine.analyze(
            state["question"]
        )

        return {"intent": intent}

    # Node 2: Database schema discovery
    def schema_node(state: AgentState):

        schema = schema_inspector.get_schema()

        return {"schema_context": schema}

    # Node 3: Clarification analysis
    def clarification_analysis_node(state: AgentState):

        clarification = clarification_engine.analyze(
            state["question"],
            state["intent"],
            state["schema_context"]
        )

        return {"clarification": clarification}

    # Node 4: Ask user if clarification is needed
    def clarification_node(state: AgentState):

        clarification = state["clarification"]

        answer = interrupt({
            "question": clarification.question,
            "reason": clarification.reason,
            "options": clarification.options
        })

        final_question = (
            state["question"]
            + "\nUser clarification: "
            + str(answer)
        )

        return {
            "clarification_answer": str(answer),
            "final_question": final_question
        }

    # Node 5: Generate SQL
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
            )
        )

        return {
            "generated_sql": generated.sql,
            "explanation": generated.explanation,
            "attempts": state.get("attempts", 0) + 1
        }

    # Node 6: Validate SQL
    def validation_node(state: AgentState):

        valid, sql, error = validation_engine.validate(
            state["generated_sql"]
        )

        if not valid:
            return {
                "validation_error": error
            }

        return {
            "generated_sql": sql,
            "validation_error": None
        }

    # Node 7: Execute SQL
    def execution_node(state: AgentState):

        result = execution_engine.execute(
            state["generated_sql"]
        )

        return {
            "results": result
        }

    # Node 8: Maximum retry reached
    def failure_node(state: AgentState):

        return {
            "error": (
                "Unable to generate valid SQL after "
                f"{state.get('attempts', 0)} attempts. "
                f"Last error: {state.get('validation_error')}"
            )
        }

    # Routing
    def clarification_router(state: AgentState):

        if (
            state["clarification"].status
            == "clarification_required"
        ):
            return "ask_clarification"

        return "generate_sql"

    def validation_router(state: AgentState):

        if state.get("validation_error") is None:
            return "execute_sql"

        if state.get("attempts", 0) < settings.MAX_SQL_RETRIES:
            return "generate_sql"

        return "failure"

    # Node: Reject unsupported SQL operations
    def reject_operation_node(state: AgentState):

        intent = state["intent"]

        return {
            "error": (
                f"{intent.operation} operation is not supported "
                "by the current DataPilot AI execution workflow."
            ),
            "status": "rejected",
            "explanation": intent.explanation
        }

    # Route based on detected operation
    def intent_router(state: AgentState):

        intent = state["intent"]

        # Initial application supports SELECT only.
        if (
            intent.intent == "SQL_QUERY"
            and intent.operation == "SELECT"
        ):
            return "continue"

        return "reject"


    # Build graph
    graph = StateGraph(AgentState)

    graph.add_node("intent", intent_node)
    graph.add_node("schema", schema_node)
    graph.add_node(
        "clarification_analysis",
        clarification_analysis_node
    )
    graph.add_node(
        "ask_clarification",
        clarification_node
    )
    graph.add_node("generate_sql", sql_generation_node)
    graph.add_node("validate_sql", validation_node)
    graph.add_node("execute_sql", execution_node)
    graph.add_node("failure", failure_node)
    graph.add_node("reject_operation", reject_operation_node)
    graph.set_entry_point("intent")

    graph.add_edge("schema", "clarification_analysis")

    graph.add_conditional_edges(
        "clarification_analysis",
        clarification_router,
        {
            "ask_clarification": "ask_clarification",
            "generate_sql": "generate_sql"
        }
    )
    graph.add_conditional_edges(
        "intent",
        intent_router,
        {
            "continue": "schema",
            "reject": "reject_operation"
        }
    )

    graph.add_edge("reject_operation", END)

    graph.add_edge("ask_clarification", "generate_sql")
    graph.add_edge("generate_sql", "validate_sql")

    graph.add_conditional_edges(
        "validate_sql",
        validation_router,
        {
            "execute_sql": "execute_sql",
            "generate_sql": "generate_sql",
            "failure": "failure"
        }
    )

    graph.add_edge("execute_sql", END)
    graph.add_edge("failure", END)

    checkpointer = MemorySaver()

    return graph.compile(
        checkpointer=checkpointer
    )
