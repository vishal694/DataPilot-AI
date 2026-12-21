from database.connection import test_connection


def test_mysql_connection():

    print("\nTesting MySQL connection...")

    result = test_connection()

    if result["success"]:

        print("Connection successful!")
        print("Database:", result["database"])
        print("MySQL Version:", result["version"])

    else:
        print("Connection failed!")
        print("Error:", result["error"])

    assert result["success"] is True


if __name__ == "__main__":
    test_mysql_connection()