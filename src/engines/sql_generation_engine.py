#This engine generates SQL after the clarification process is complete.
from langchain_core.prompts import ChatPromptTemplate

from core.llm import LLMFactory
from schemas.ai_schemas import SQLGenerationResult
from prompts.templates import SQL_GENERATION_PROMPT


class SQLGenerationEngine:

    def __init__(self):

        self.llm = LLMFactory.get_structured_llm(
            "sql",
            SQLGenerationResult
        )

        self.prompt = ChatPromptTemplate.from_template(
            SQL_GENERATION_PROMPT
        )

        self.chain = self.prompt | self.llm

    def generate(
        self,
        question,
        schema,
        intent,
        clarification_answer=None,
        validation_error=None
    ):

        return self.chain.invoke({
            "question": question,
            "schema": schema,
            "intent": intent.model_dump_json(),
            "clarification_answer": (
                clarification_answer or "None"
            ),
            "validation_error": (
                validation_error or "None"
            )
        })