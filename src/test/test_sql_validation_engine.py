
from config.settings import settings
from engines.sql_validation_engine import SQLValidationEngine


def test_sql_validation(monkeypatch):

    validator = SQLValidationEngine()
    monkeypatch.setattr(settings, "ENABLE_QUERY_EXECUTION", True)
    monkeypatch.setattr(settings, "ALLOW_SELECT", True)
    monkeypatch.setattr(settings, "ALLOW_INSERT", True)
    monkeypatch.setattr(settings, "ALLOW_UPDATE", True)
    monkeypatch.setattr(settings, "ALLOW_DELETE", True)

    test_cases = [
        (
            "Simple SELECT",
            "SELECT * FROM customers",
            True
        ),
        (
            "SELECT with WHERE",
            "SELECT * FROM customers WHERE id = 1",
            True
        ),
        (
            "SELECT with LIMIT",
            "SELECT * FROM customers LIMIT 10",
            True
        ),
        (
            "SELECT without LIMIT",
            "SELECT * FROM customers",
            True
        ),
        (
            "INSERT allowed",
            "INSERT INTO customers (name) VALUES ('John')",
            True
        ),
        (
            "UPDATE blocked",
            "UPDATE customers SET name = 'Alex'",
            False
        ),
        (
            "UPDATE with WHERE allowed",
            "UPDATE customers SET name = 'Alex' WHERE id = 1",
            True
        ),
        (
            "DELETE blocked",
            "DELETE FROM customers",
            False
        ),
        (
            "DELETE with WHERE allowed",
            "DELETE FROM customers WHERE id = 1",
            True
        ),
        (
            "DROP blocked",
            "DROP TABLE customers",
            False
        ),
        (
            "Multiple statements blocked",
            "SELECT * FROM customers; DELETE FROM customers",
            False
        ),
    ]

    print("\n========== SQL VALIDATION TEST ==========\n")

    for name, sql, expected in test_cases:

        is_valid, normalized_sql, error = validator.validate(sql)

        status = "PASS" if is_valid == expected else "FAIL"

        print(f"{status} | {name}")
        assert is_valid is expected, f"Validation mismatch for {name}: {error}"

        if is_valid:
            print(f"SQL: {normalized_sql}")
        else:
            print(f"Reason: {error}")

        print("-" * 50)


if __name__ == "__main__":
    test_sql_validation()
