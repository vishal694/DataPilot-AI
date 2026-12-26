#This engine identifies whether the user needs to provide additional information.
from langchain_core.prompts import ChatPromptTemplate

from core.llm import LLMFactory
from schemas.ai_schemas import ClarificationResult
from prompts.templates import CLARIFICATION_PROMPT

# use this engine to analyze the user's question, detected intent, and database schema to determine if clarification is needed.
class ClarificationEngine:

    def __init__(self):

        self.llm = LLMFactory.get_structured_llm(
            "clarification",
            ClarificationResult
        )

        self.prompt = ChatPromptTemplate.from_messages([
            ("system", CLARIFICATION_PROMPT),
            (
                "human",
                """
                User question:
                {question}

                Detected intent:
                {intent}

                Database schema:
                {schema}
                """
            )
        ])

        self.chain = self.prompt | self.llm

    def analyze(
        self,
        question,
        intent,
        schema
    ):

        return self.chain.invoke({
            "question": question,
            "intent": intent.model_dump_json(),
            "schema": schema
        })