from config.settings import settings


def test_settings():

    print("Application:", settings.APP_NAME)
    print("Database:", settings.DATABASE_TYPE)
    print("SQL Dialect:", settings.SQL_DIALECT)

    print("Max SQL Retries:", settings.MAX_SQL_RETRIES)
    print("Max Result Rows:", settings.MAX_RESULT_ROWS)
    print("Query Timeout:", settings.QUERY_TIMEOUT_SECONDS)

    print("SELECT:", settings.ALLOW_SELECT)
    print("INSERT:", settings.ALLOW_INSERT)
    print("UPDATE:", settings.ALLOW_UPDATE)
    print("DELETE:", settings.ALLOW_DELETE)

    print("DROP:", settings.ALLOW_DROP)
    print("TRUNCATE:", settings.ALLOW_TRUNCATE)

    print("Configuration loaded successfully.")


if __name__ == "__main__":
    test_settings()