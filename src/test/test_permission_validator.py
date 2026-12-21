from validator.permission_validator import PermissionValidator

def test_permission_validator():

    test_cases = [
        ("SELECT", True),
        ("SHOW", True),
        ("INSERT", True),
        ("UPDATE", True),
        ("DELETE", True),
        ("CREATE", True),
        ("ALTER", True),
        ("DROP", False),
        ("TRUNCATE", False),
        ("GRANT", False),
        ("REVOKE", False),
        ("CALL", False),
    ]

    print("\n========== PERMISSION VALIDATOR TEST ==========\n")

    for query_type, expected in test_cases:
        try:
            result = PermissionValidator.validate(query_type)
            actual = result
        except PermissionError:
            actual = False

        status = "PASS" if actual == expected else "FAIL"

        print(
            f"{status} | Operation: {query_type} "
            f"| Expected: {expected} | Actual: {actual}"
        )
        assert actual is expected, f"Permission mismatch for {query_type}"


if __name__ == "__main__":
    test_permission_validator()
