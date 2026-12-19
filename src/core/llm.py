
from functools import lru_cache
from langchain_openai import ChatOpenAI

from config.settings import settings


class LLMFactory:

    @staticmethod
    @lru_cache(maxsize=5)
    def get_llm(role: str = "default"):

        model = settings.get_model(role)

        return ChatOpenAI(
            model=model,
            api_key=settings.OPENROUTER_API_KEY,
            base_url="https://openrouter.ai/api/v1",
            temperature=0
        )

    @staticmethod
    def get_structured_llm(role: str, schema):
        llm = LLMFactory.get_llm(role)
        return llm.with_structured_output(schema)
