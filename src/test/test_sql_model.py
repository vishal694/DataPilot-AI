from langchain_openai import ChatOpenAI
from config.settings import settings

def test_sql_model():

    llm = ChatOpenAI(
        model=settings.OPENROUTER_MODEL_SQL,
        api_key=settings.OPENROUTER_API_KEY,
        base_url="https://openrouter.ai/api/v1",
        temperature=0,
        max_retries=0,
        timeout=60
    )

    response = llm.invoke("""
    Generate a MySQL SELECT query.

    Table: orders
    Columns: id, customer_name, amount, order_date

    Question: Find the top 5 customers by total order amount.

    Return only SQL.
    """)

    print(response.content)


if __name__ == "__main__":
    test_sql_model()