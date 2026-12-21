
from langchain_core.prompts import ChatPromptTemplate

from core.llm import LLMFactory
from database.dialect_manager import DialectManager


class SQLRepairEngine:

    def __init__(self):
        self.llm = LLMFactory.get_llm("repair")

        self.prompt = ChatPromptTemplate.from_messages([
            (
                "system",
                """
                You are an expert SQL debugging assistant.

                Your task is to repair invalid SQL queries.

                Database dialect:
                {dialect}

                Database schema:
                {schema}

                Rules:
                1. Correct SQL syntax and schema-related errors.
                2. Preserve the original query's intent.
                3. Generate only one SQL statement.
                4. Generate SELECT queries only.
                5. Never generate INSERT, UPDATE, DELETE, DROP,
                   ALTER, CREATE or TRUNCATE.
                6. Do not invent table or column names.
                7. Return only the corrected SQL.
                8. Do not include Markdown or explanations.
                """
            ),
            (
                "human",
                """
                Original SQL:
                {sql}

                Validation or execution error:
                {error}

                Return the corrected SQL.
                """
            )
        ])

    def repair(self, sql: str, error: str, schema: str = "") -> str:

        if not sql or not sql.strip():
            raise ValueError("Original SQL cannot be empty.")

        if not error or not error.strip():
            raise ValueError("Repair error cannot be empty.")

        chain = self.prompt | self.llm

        response = chain.invoke({
            "dialect": DialectManager.get_dialect(),
            "schema": schema,
            "sql": sql,
            "error": error
        })

        repaired_sql = response.content.strip()

        # Remove Markdown code fences if the model adds them.
        if repaired_sql.startswith("```"):
            lines = repaired_sql.splitlines()

            if lines[-1].strip() == "```":
                lines = lines[1:-1]
            else:
                lines = lines[1:]

            repaired_sql = "\n".join(lines).strip()

        if not repaired_sql:
            raise ValueError("LLM returned empty repaired SQL.")

        return repaired_sql
