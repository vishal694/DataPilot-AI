import pytest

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

    assert result is expected
    assert engine.chain.inputs == {"question": question}


def test_unsupported_operation_is_rejected_before_schema_inspection(monkeypatch):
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

    assert result["error"] == (
        "DROP operation is not supported by the current "
        "DataPilot AI execution workflow."
    )
    assert result["status"] == "rejected"
