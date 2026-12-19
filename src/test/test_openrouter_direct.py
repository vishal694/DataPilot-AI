import requests
from config.settings import settings

url = "https://openrouter.ai/api/v1/chat/completions"

payload = {
    "model": settings.OPENROUTER_MODEL_SQL,
    "messages": [
        {
            "role": "user",
            "content": """
            Generate a MySQL SELECT query.

            Table: orders
            Columns: id, customer_name, amount, order_date

            Question: Find the top 5 customers by total order amount.

            Return only SQL.
            """
        }
    ],
    "temperature": 0
}

headers = {
    "Authorization": f"Bearer {settings.OPENROUTER_API_KEY}",
    "Content-Type": "application/json"
}

try:
    response = requests.post(
        url,
        headers=headers,
        json=payload,
        timeout=60
    )

    print("HTTP STATUS:", response.status_code)
    print("MODEL:", settings.OPENROUTER_MODEL_SQL)
    print("RESPONSE:")

    print(response.text)

except requests.RequestException as e:
    print("Connection error:", str(e))