from src.database.schema_inspector import (
    get_database_schema,
    get_schema_as_string
)

if __name__ == "__main__":

    print("DATABASE SCHEMA")
    print("========================")

    schema = get_database_schema()

    for table, details in schema.items():

        print(f"\nTable: {table}")

        columns = details["columns"]

        if isinstance(columns, dict):

            for name, data_type in columns.items():
                print(f"  {name}: {data_type}")

        elif isinstance(columns, list):

            for column in columns:

                if isinstance(column, dict):
                    print(
                        f"  {column['name']}: {column['type']}"
                    )
                else:
                    print(f"  Column: {column}")

        print("Primary Keys:", details.get("primary_keys", []))
        print("Foreign Keys:", details.get("foreign_keys", []))
        

    print("\nFULL SCHEMA CONTEXT")
    print("========================")
    print(get_schema_as_string())
