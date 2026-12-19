import requests
from config.settings import settings

url = "https://openrouter.ai/api/v1/key"

response = requests.get(
    url,
    headers={
        "Authorization": f"Bearer {settings.OPENROUTER_API_KEY}"
    },
    timeout=30
)

print("Status:", response.status_code)
print("Account information:")

print(response.json())