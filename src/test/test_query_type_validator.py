
from validator.query_type_validator import QueryTypeValidator

import pytest


def test_truncate_table_is_identified_as_truncate():
    assert QueryTypeValidator.identify("TRUNCATE TABLE customers") == "TRUNCATE"


def test_query_types():

    test_queries = {
        "SELECT": "SELECT * FROM customers",
        "INSERT": "INSERT INTO customers (name) VALUES ('John')",
        "UPDATE": "UPDATE customers SET name = 'Alex' WHERE id = 1",
        "DELETE": "DELETE FROM customers WHERE id = 1",
        "CREATE": "CREATE TABLE test_table (id INT PRIMARY KEY)",
        "ALTER": "ALTER TABLE customers ADD COLUMN age INT",
        "DROP": "DROP TABLE test_table",
        "TRUNCATE": "TRUNCATE TABLE test_table",
        "SHOW": "SHOW TABLES",
        "SHOW": "DESCRIBE customers",
    }

    print("\n========== QUERY TYPE TEST ==========\n")

    for expected, sql in test_queries.items():

        actual = QueryTypeValidator.identify(sql)
        assert actual == expected, f"Expected {expected}, got {actual}"


def test_multiple_statements():

    sql = "SELECT * FROM customers; DELETE FROM customers"

    with pytest.raises(ValueError, match="Only one SQL statement is allowed"):
        QueryTypeValidator.identify(sql)


if __name__ == "__main__":
    test_query_types()
    test_multiple_statements()
