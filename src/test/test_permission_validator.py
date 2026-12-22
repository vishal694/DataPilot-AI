
from validator.permission_validator import PermissionValidator


def test_permissions():

    operations = [
        "SELECT",
        "SHOW",
        "INSERT",
        "UPDATE",
        "DELETE",
        "CREATE",
        "ALTER",
        "DROP",
        "TRUNCATE"
    ]

    print("\n--- Permission Validator Tests ---")

    for operation in operations:

        try:
            allowed = PermissionValidator.validate(operation)

            confirmation = (
                PermissionValidator.requires_confirmation(operation)
            )

            print(
                f"{operation}: "
                f"Allowed={allowed}, "
                f"Confirmation Required={confirmation}"
            )

        except PermissionError as error:

            print(f"{operation}: DENIED - {error}")


if __name__ == "__main__":
    test_permissions()
