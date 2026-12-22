
import uuid

from langgraph.types import Command
from graph.workflow import build_workflow


def display_results(state):
    """Display the final workflow output."""

    print("\n========== FINAL OUTPUT ==========")

    if state.get("error"):
        print("\nERROR:", state["error"])
        return

    generated_sql = state.get("generated_sql")

    if generated_sql:
        print("\nGenerated SQL:")
        print(generated_sql)

    explanation = state.get("explanation")

    if explanation:
        print("\nExplanation:")
        print(explanation)

    result = state.get("results")

    if isinstance(result, dict):

        if not result.get("success"):
            print("\nExecution Error:")
            print(result.get("error", "Unknown execution error"))
        else:
            query_type = result.get("query_type")

            if query_type in {"SELECT", "SHOW"}:
                print("\nQuery Results:")

                columns = result.get("columns", [])
                rows = result.get("rows", [])

                if not rows:
                    print("No records found.")
                else:
                    print(" | ".join(columns))
                    print("-" * 70)

                    for row in rows:
                        print(
                            " | ".join(
                                str(row.get(column))
                                for column in columns
                            )
                        )

                print(
                    f"\nTotal displayed rows: "
                    f"{result.get('row_count', len(rows))}"
                )

            else:
                print("\nExecution successful.")
                print("Operation:", query_type)
                print("Affected rows:", result.get("affected_rows", 0))

            print(
                "Execution time:",
                result.get("execution_time_ms", 0),
                "ms"
            )

    elif result is not None:
        print("\nResult:")
        print(result)

    print("\nStatus:", state.get("status", "completed"))
    print("\n==================================")


def handle_interrupt(interrupt_info):
    """Display clarification or confirmation and collect a response."""

    print("\n" + "=" * 60)

    if not isinstance(interrupt_info, dict):
        print(interrupt_info)
        return input("\nYour response: ").strip()

    # Clarification question
    if interrupt_info.get("question"):
        print("\nQUESTION:")
        print(interrupt_info["question"])

    # Confirmation message
    if interrupt_info.get("message"):
        print("\nMESSAGE:")
        print(interrupt_info["message"])

    if interrupt_info.get("reason"):
        print("\nReason:")
        print(interrupt_info["reason"])

    options = interrupt_info.get("options", [])

    if options:
        print("\nOptions:")

        for index, option in enumerate(options, 1):
            print(f"{index}. {option}")

    # SQL confirmation details
    if interrupt_info.get("sql"):
        print("\nSQL to be executed:")
        print(interrupt_info["sql"])

    if interrupt_info.get("explanation"):
        print("\nExplanation:")
        print(interrupt_info["explanation"])

    print("=" * 60)

    return input("\nYour response: ").strip()


def run_workflow(graph, question, config, thread_id):
    """Execute workflow and resume human-interaction interrupts."""

    state = graph.invoke(
        {
            "question": question,
            "attempts": 0,
            "thread_id": thread_id
        },
        config=config
    )

    while state.get("__interrupt__"):

        interrupt_item = state["__interrupt__"][0]
        interrupt_info = interrupt_item.value

        answer = handle_interrupt(interrupt_info)

        if not answer:
            print("Response cannot be empty.")
            answer = input("Please enter your response: ").strip()

        if not answer:
            raise ValueError("No response provided to workflow.")

        # Resume the paused workflow.
        state = graph.invoke(
            Command(resume=answer),
            config=config
        )

    return state


def main():

    print("\n==========================================")
    print("       DATAPILOT AI - TEXT TO SQL")
    print("==========================================")

    graph = build_workflow()

    print("\nDataPilot AI started.")
    print("Type 'exit' to close application.")

    while True:

        question = input("\nEnter your question: ").strip()

        if question.lower() in {"exit", "quit"}:
            print("\nApplication closed.")
            break

        if not question:
            print("Please enter a valid question.")
            continue

        # A separate conversation thread for each question.
        thread_id = str(uuid.uuid4())

        config = {
            "configurable": {
                "thread_id": thread_id
            },
            "run_name": "DataPilot AI Workflow",
            "tags": ["datapilot-ai", "text-to-sql"],
            "metadata": {
                "application": "DataPilot AI"
            }
        }

        try:

            state = run_workflow(
                graph=graph,
                question=question,
                config=config,
                thread_id=thread_id
            )

            display_results(state)

        except KeyboardInterrupt:
            print("\nCurrent operation interrupted.")

        except Exception as error:
            print("\nApplication Error:", str(error))


if __name__ == "__main__":
    main()
