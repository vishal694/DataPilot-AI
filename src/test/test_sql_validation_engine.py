
from engines.sql_validation_engine import SQLValidationEngine


def test_sql_validation():

    validator = SQLValidationEngine()

    test_queries = [
        "SELECT * FROM customers",
        "SELECT * FROM customers LIMIT 500",
        "SHOW TABLES",
        "INSERT INTO customers (name) VALUES ('Test')",
        "UPDATE customers SET name = 'Test' WHERE id = 1",
        "UPDATE customers SET name = 'Test'",
        "DELETE FROM customers WHERE id = 1",
        "DELETE FROM customers",
        "CREATE TABLE test_table (id INT)",
        "DROP TABLE test_table",
        "SELECT * FROM customers; DROP TABLE customers",
    ]

    for sql in test_queries:

        success, normalized_sql, error = validator.validate(sql)

        print("\nSQL:", sql)
        print("Valid:", success)
        print("Normalized SQL:", normalized_sql)
        print("Error:", error)


if __name__ == "__main__":
    test_sql_validation()
