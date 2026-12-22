
from validator.query_type_validator import QueryTypeValidator


test_queries = [
    ("SELECT * FROM orders", "SELECT"),
    ("SHOW TABLES", "SHOW"),
    ("INSERT INTO orders (status) VALUES ('NEW')", "INSERT"),
    ("UPDATE orders SET status = 'DONE' WHERE id = 1", "UPDATE"),
    ("DELETE FROM orders WHERE id = 1", "DELETE"),
    ("CREATE TABLE test_table (id INT)", "CREATE"),
    ("ALTER TABLE orders ADD COLUMN test_col INT", "ALTER"),
    ("DROP TABLE test_table", "DROP"),
    ("TRUNCATE TABLE orders", "TRUNCATE"),
]

for sql, expected in test_queries:

    try:
        actual = QueryTypeValidator.identify(sql)

        assert actual == expected, (
            f"Expected {expected}, received {actual}"
        )

        print(f"PASS: {expected} -> {sql}")

    except Exception as error:
        print(f"FAIL: {sql}")
        print("Reason:", error)


invalid_queries = [
    "",
    "SELECT * FROM orders; DELETE FROM orders",
    "GRANT ALL PRIVILEGES ON orders.* TO 'user'",
    "USE orders",
]

for sql in invalid_queries:

    try:
        QueryTypeValidator.identify(sql)
        print(f"FAIL: Unexpectedly accepted: {sql}")

    except ValueError:
        print(f"PASS: Rejected: {sql}")
