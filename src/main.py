
from uuid import uuid4

from langgraph.types import Command

from graph.workflow import build_workflow


def display_results(state):

    print("\n========== FINAL OUTPUT ==========")

    if state.get("error"):
        print("ERROR:", state["error"])
        return

    print("\nGenerated SQL:")
    print(state.get("generated_sql"))

    print("\nExplanation:")
    print(state.get("explanation"))

    result = state.get("results", {})

    if not result.get("success"):
        print("\nExecution Error:")
        print(result.get("error"))
        return

    print("\nQuery Results:")

    columns = result.get("columns", [])
    rows = result.get("rows", [])

    if not rows:
        print("No records found.")
        return

    print(" | ".join(columns))
    print("-" * 60)

    for row in rows:
        print(" | ".join(str(row.get(c)) for c in columns))

    print(f"\nTotal displayed rows: {result['row_count']}")


def main():

    graph = build_workflow()

    print("\nTEXT-TO-SQL WITH CLARIFICATION ENGINE")
    print("Type 'exit' to close application.")

    while True:

        question = input("\nEnter your question: ").strip()

        if question.lower() in ["exit", "quit"]:
            print("Application closed.")
            break

        if not question:
            continue

        thread_id = str(uuid4())

        config = {
            "configurable": {
                "thread_id": thread_id
            }
        }

        try:

            state = graph.invoke(
                {
                    "question": question,
                    "attempts": 0
                },
                config=config
            )

            # Handle clarification interrupt
            while state.get("__interrupt__"):

                interrupt_info = state["__interrupt__"][0].value

                print("\nCLARIFICATION REQUIRED")
                print(interrupt_info["question"])

                if interrupt_info.get("reason"):
                    print("Reason:", interrupt_info["reason"])

                options = interrupt_info.get("options", [])

                for index, option in enumerate(options, 1):
                    print(f"{index}. {option}")

                answer = input("\nYour answer: ").strip()

                if not answer:
                    print("Please provide an answer.")
                    break

                state = graph.invoke(
                    Command(resume=answer),
                    config=config
                )

            else:
                display_results(state)

        except KeyboardInterrupt:
            print("\nCurrent operation interrupted.")

        except Exception as error:
            print("\nApplication Error:", str(error))


if __name__ == "__main__":
    main()
