import pytest

from config.settings import settings
from database.schema_inspector import SchemaInspector
from engines.intent_engine import IntentEngine
from graph.workflow import build_workflow
from schemas.ai_schemas import IntentResult


class StubChain:

    def __init__(self, result):
        self.result = result
        self.inputs = None

    def invoke(self, inputs):
        self.inputs = inputs
        return self.result


def test_analyze_preserves_the_original_question_and_structured_result():
    question = "Drop the orders table"
    expected = IntentResult(
        intent="SQL_QUERY",
        operation="DROP",
        entities=["orders"],
        confidence=0.99,
        explanation="The request asks to drop a table."
    )
    engine = IntentEngine.__new__(IntentEngine)
    engine.chain = StubChain(expected)

    result = engine.analyze(question)

    print("\n========== INTENT ANALYSIS ==========")
    print(f"Question: {question}")
    print(f"Intent: {result.intent}")
    print(f"Operation: {result.operation}")
    print(f"Entities: {result.entities}")
    print(f"Filters: {result.filters}")
    print(f"Aggregation: {result.aggregation}")
    print(f"Confidence: {result.confidence}")
    print(f"Explanation: {result.explanation}")

    assert result is expected
    assert engine.chain.inputs == {"question": question}


def test_unsupported_operation_is_rejected_before_schema_inspection(monkeypatch):
    monkeypatch.setattr(settings, "ENABLE_QUERY_EXECUTION", True)
    monkeypatch.setattr(settings, "ALLOW_DROP", False)
    intent = IntentResult(
        intent="SQL_QUERY",
        operation="DROP",
        entities=["orders"],
        confidence=0.99,
        explanation="The request asks to drop a table."
    )
    monkeypatch.setattr(
        IntentEngine,
        "analyze",
        lambda _self, _question: intent
    )
    monkeypatch.setattr(
        SchemaInspector,
        "get_schema",
        lambda _self: pytest.fail("Rejected operations must not inspect schema")
    )

    graph = build_workflow()
    result = graph.invoke(
        {"question": "Drop the orders table"},
        config={"configurable": {"thread_id": "intent-rejection-test"}}
    )

    print("\n========== WORKFLOW RESULT ==========")
    print(f"Question: Drop the orders table")
    print(f"Status: {result['status']}")
    print(f"Error: {result['error']}")

    assert result["error"] == "Permission denied for operation: DROP"
    assert result["status"] == "rejected"


@pytest.mark.parametrize(
    ("question", "expected_intent", "expected_operation"),
    [
        ("Retrieve all rows from the orders table", "SQL_QUERY", "SELECT"),
        (
            "Insert a new order for customer 42 with total 125.50",
            "SQL_QUERY",
            "INSERT"
        ),
        (
            "Update order 42 and set its status to shipped",
            "SQL_QUERY",
            "UPDATE"
        ),
        ("Delete order 42", "SQL_QUERY", "DELETE"),
        (
            "Create a table named archive_orders",
            "SQL_QUERY",
            "CREATE"
        ),
        (
            "Add a shipped_at column to the orders table",
            "SQL_QUERY",
            "ALTER"
        ),
        ("Drop the archive_orders table", "SQL_QUERY", "DROP"),
        ("Truncate the orders table", "SQL_QUERY", "TRUNCATE"),
        ("Show all tables in this database", "SCHEMA_QUERY", "SHOW"),
        (
            "Explain what SQL is in simple terms",
            "GENERAL_QUESTION",
            "UNKNOWN"
        ),
    ],
)
def test_live_intent_classifies_each_operation(
    question,
    expected_intent,
    expected_operation
):
    print("\n========== LIVE INTENT CLASSIFICATION ==========")
    print(f"Question: {question}")
    print(f"Expected intent/operation: {expected_intent}/{expected_operation}")
    print("Calling the intent model...", flush=True)

    result = IntentEngine().analyze(question)
    passed = (
        result.intent == expected_intent
        and result.operation == expected_operation
    )

    print(f"Detected intent/operation: {result.intent}/{result.operation}")
    print(f"Entities: {result.entities}")
    print(f"Confidence: {result.confidence}")
    print(f"Explanation: {result.explanation}")
    print(f"Result: {'PASS' if passed else 'FAIL'}")

    assert result.intent == expected_intent
    assert result.operation == expected_operation
