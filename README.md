# Text-to-SQL with a Clarification Engine

A Python command-line application that turns natural-language questions into SQL. It inspects the connected database schema, asks a follow-up question when the request is ambiguous, validates generated SQL, and executes the query. The database and SQL validator are currently configured for MySQL.

[Read the architecture guide](./ARCHITECTURE.md) for module responsibilities, workflow diagrams, shared state, and execution boundaries.

## How it works

1. Classifies the user's intent and requested database operation.
2. Rejects requests unless they are classified as `SQL_QUERY` with a `SELECT` operation.
3. Reads table, column, key, and index metadata from the configured MySQL database.
4. Requests clarification when needed.
5. Generates SQL through OpenRouter.
6. Validates SQL as one `SELECT` or `UNION` statement and applies a maximum row limit.
7. Executes the query and displays the results.

Schema queries, general questions, and non-`SELECT` SQL operations are currently rejected before schema inspection or SQL generation.

**Known dialect mismatch:** the SQL-generation prompt still requests PostgreSQL syntax, while validation parses MySQL. This can cause generated SQL to fail validation and retry.

## Requirements

- Python 3.10 or later
- A MySQL database with tables accessible to the configured database user
- An OpenRouter API key and a model identifier

## Setup

From the project root, create and activate a virtual environment, then install the dependencies:

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Create a `.env` file in the project root with the following required settings:

```dotenv
OPENROUTER_API_KEY=your_openrouter_api_key
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
OPENROUTER_MODEL_DEFAULT=your_model_identifier
DATABASE_TYPE=mysql
SQL_DIALECT=mysql
DATABASE_URL=mysql+pymysql://user:password@localhost:3306/database_name
```

Optional settings include per-stage model names (`OPENROUTER_MODEL_INTENT`, `OPENROUTER_MODEL_CLARIFICATION`, `OPENROUTER_MODEL_SQL`, and `OPENROUTER_MODEL_REPAIR`), LangSmith settings, connection-pool settings, and execution/result settings such as `MAX_SQL_RETRIES` and `MAX_RESULT_ROWS`. See [ARCHITECTURE.md](./ARCHITECTURE.md) for the current active behavior and settings that are not wired into the workflow.

## Run

From the project root:

```powershell
python src\main.py
```

Enter a question at the prompt. If the application needs more detail, answer its clarification question. Type `exit` or `quit` to close it.

## Safety note

The active workflow restricts generated statements to `SELECT`/`UNION` queries and caps returned rows. The executor does not currently enforce a read-only transaction or apply `QUERY_TIMEOUT_SECONDS`; use a database account with read-only access and only the minimum permissions required. Never commit API keys, database credentials, or your `.env` file.
