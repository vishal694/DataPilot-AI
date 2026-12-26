
# Automatically reads database metadata.
# No LLM call required.

from sqlalchemy import inspect
from sqlalchemy.exc import SQLAlchemyError

from database.connection import engine

# use this engine to inspect the database schema and retrieve metadata such as tables, columns, primary keys, foreign keys, and indexes.
class SchemaInspector:

    def __init__(self):
        self.engine = engine

    def get_schema(self):

        try:
            inspector = inspect(self.engine)

            schema_details = []

            tables = inspector.get_table_names()

            if not tables:
                return "No tables found in the database."

            schema_details.append(
                "DATABASE SCHEMA"
            )

            for table in tables:

                schema_details.append(f"\nTable: {table}")

                # Columns
                columns = inspector.get_columns(table)

                for column in columns:

                    nullable = (
                        "NULL" if column["nullable"]
                        else "NOT NULL"
                    )

                    schema_details.append(
                        f"  Column: {column['name']} "
                        f"| Type: {column['type']} "
                        f"| {nullable}"
                    )

                # Primary Keys
                primary_keys = (
                    inspector.get_pk_constraint(table)
                    .get("constrained_columns", [])
                )

                if primary_keys:
                    schema_details.append(
                        f"  Primary Key: {', '.join(primary_keys)}"
                    )

                # Foreign Keys
                foreign_keys = inspector.get_foreign_keys(table)

                for fk in foreign_keys:

                    schema_details.append(
                        f"  Foreign Key: "
                        f"{fk['constrained_columns']} -> "
                        f"{fk['referred_table']}."
                        f"{fk['referred_columns']}"
                    )

                # Indexes
                indexes = inspector.get_indexes(table)

                for index in indexes:

                    schema_details.append(
                        f"  Index: {index['name']} "
                        f"| Columns: {index['column_names']} "
                        f"| Unique: {index['unique']}"
                    )

            return "\n".join(schema_details)

        except SQLAlchemyError as exc:

            raise RuntimeError(
                f"Unable to inspect database schema: {exc}"
            ) from exc
