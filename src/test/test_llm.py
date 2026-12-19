from core.llm import LLMFactory

def test_openrouter_connection():

    print("================================")
    print("       LLM PROMPT TESTER")
    print("================================")

    llm = LLMFactory.get_llm("intent")

    while True:
        prompt = input("\nEnter your prompt (type 'exit' to quit): ")
        
        if prompt.lower() == "exit":
            print("Testing completed!")
            break

        if not prompt.strip():
            print("Please enter a valid prompt.")
            continue

        try:
            print("\nGenerating response...\n")

            response = llm.invoke(prompt)

            print("========== AI RESPONSE ==========")
            print(response.content)
            print("=================================")

        except Exception as e:
            print(f"\nError: {str(e)}")


if __name__ == "__main__":
    test_openrouter_connection()
