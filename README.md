# Text-to-SQL with a Clarification Engine

A Python command-line application that turns natural-language questions into SQL. It inspects the connected database schema, asks a follow-up question when the request is ambiguous, validates generated SQL, and executes the query.

[Read the architecture guide](./ARCHITECTURE.md) for module responsibilities, workflow diagrams, shared state, and execution boundaries.

## How it works

1. Classifies the user's intent.
2. Reads table and column metadata from the configured database.
3. Requests clarification when needed.
4. Generates SQL through OpenRouter.
5. Validates the SQL as a single `SELECT` query and applies a maximum row limit.
6. Executes the query and displays the results.

## Requirements

- Python 3.10 or later
- A PostgreSQL database with tables accessible to the configured database user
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
OPENROUTER_MODEL_DEFAULT=your_model_identifier
DATABASE_URL=postgresql+psycopg://user:password@localhost:5432/database_name
```

Optional settings include `OPENROUTER_MODEL_INTENT`, `OPENROUTER_MODEL_CLARIFICATION`, `OPENROUTER_MODEL_SQL`, `OPENROUTER_MODEL_REPAIR`, `LANGSMITH_TRACING`, `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT`, `MAX_SQL_RETRIES`, `MAX_RESULT_ROWS`, and `QUERY_TIMEOUT_SECONDS`.

## Run

From the project root:

```powershell
python src\main.py
```

Enter a question at the prompt. If the application needs more detail, answer its clarification question. Type `exit` or `quit` to close it.

## Safety note

The application restricts generated statements to `SELECT` queries and caps returned rows, but these checks are not a substitute for database permissions. Use a database account with read-only access and only the minimum permissions required. Never commit API keys, database credentials, or your `.env` file.
