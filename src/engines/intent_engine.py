#This engine understands what the user wants before generating SQL.
from langchain_core.prompts import ChatPromptTemplate

from core.llm import LLMFactory
from schemas.ai_schemas import IntentResult
from prompts.templates import INTENT_PROMPT

# use this engine to analyze the user's question and determine the intent before generating SQL queries.
# It utilizes a structured LLM to process the input and return an IntentResult object that encapsulates the user's intent.
class IntentEngine:

    def __init__(self):
        self.llm = LLMFactory.get_structured_llm(
            "intent",
            IntentResult
        )

        self.prompt = ChatPromptTemplate.from_messages([
            ("system", INTENT_PROMPT),
            ("human", "{question}")
        ])

        self.chain = self.prompt | self.llm

    def analyze(self, question: str) -> IntentResult:

        return self.chain.invoke({
            "question": question
        })