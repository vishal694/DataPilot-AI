
from engines.execution_engine import SQLExecutionEngine
from engines.sql_validation_engine import SQLValidationEngine


def test_execution_engine():

    validator = SQLValidationEngine()
    executor = SQLExecutionEngine()

    sql = "SELECT * FROM customers"

    # Validate before execution
    is_valid, normalized_sql, error = validator.validate(sql)

    if not is_valid:
        print("SQL Validation Failed:", error)
        return

    # Execute validated SQL
    result = executor.execute(normalized_sql)

    print("\n========== EXECUTION RESULT ==========\n")

    for key, value in result.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    test_execution_engine()
