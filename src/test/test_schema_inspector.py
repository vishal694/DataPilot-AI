from database.schema_inspector import SchemaInspector


def test_schema():

    inspector = SchemaInspector()

    schema = inspector.get_schema()

    print("\n========== DATABASE SCHEMA ==========\n")
    print(schema)


if __name__ == "__main__":
    test_schema()