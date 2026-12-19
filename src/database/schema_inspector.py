#This file automatically reads database metadata. It does not need an LLM call.
from sqlalchemy import inspect

from database.connection import engine

class SchemaInspector:

    def get_schema(self):

        inspector = inspect(engine)

        schema_details = []

        for table in inspector.get_table_names():

            schema_details.append(
                f"\nTable: {table}"
            )

            for column in inspector.get_columns(table):

                schema_details.append(
                    f"  Column: {column['name']} "
                    f"| Type: {column['type']}"
                )

            primary_keys = inspector.get_pk_constraint(
                table
            ).get("constrained_columns", [])

            if primary_keys:
                schema_details.append(
                    f"  Primary Key: {primary_keys}"
                )

            foreign_keys = inspector.get_foreign_keys(
                table
            )

            for fk in foreign_keys:

                schema_details.append(
                    f"  Foreign Key: "
                    f"{fk['constrained_columns']} -> "
                    f"{fk['referred_table']}."
                    f"{fk['referred_columns']}"
                )

        return "\n".join(schema_details)