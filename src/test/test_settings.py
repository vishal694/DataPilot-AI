from config.settings import settings

print("OpenRouter key loaded:", bool(settings.OPENROUTER_API_KEY))
print("OpenRouter model:", settings.OPENROUTER_MODEL)

print("LangSmith tracing:", settings.LANGSMITH_TRACING)
print("LangSmith API key loaded:", bool(settings.LANGSMITH_API_KEY))
print("Database configured:", bool(settings.DATABASE_URL))