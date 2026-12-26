# DataPilot AI: Text-to-SQL with Voice Input

A Python command-line application that accepts database questions through text or voice, asks follow-up questions when needed, validates generated SQL, and executes supported operations against MySQL.

[Read the architecture guide](./ARCHITECTURE.md) for module responsibilities, workflow diagrams, shared state, and execution boundaries.

## How it works

1. Classifies the user's intent and requested database operation, then checks the operation permission.
2. Rejects unsupported request categories or operations.
3. Reads table, column, key, and index metadata from the configured MySQL database.
4. Requests clarification when needed.
5. Generates SQL through OpenRouter and verifies the generated operation matches the requested operation.
6. Validates one SQL statement and applies operation-specific safeguards.
7. Requests confirmation for schema-changing operations that reach the confirmation stage.
8. Executes supported operations and displays the result.

The executor currently supports `SELECT`, `INSERT`, `UPDATE`, and `DELETE`. `UPDATE` and `DELETE` require a `WHERE` condition. `SHOW`, `CREATE`, and `ALTER` can pass earlier workflow checks but are not supported by the executor yet; `DROP` and `TRUNCATE` are blocked by the permission validator. General questions and unsupported operation categories are rejected.

## Voice input

The CLI can record a microphone question, transcribe it locally with Faster Whisper, and ask for confirmation before running the query workflow.

- Voice mode records up to 7 seconds of audio per request.
- Transcription uses the English `base.en` Faster Whisper model on CPU.
- Audio is stored as a WAV file under `data/audio/`.
- The recognized text is displayed before you confirm or cancel the request.

Voice mode requires a working microphone and the following additional Python packages:

```powershell
python -m pip install faster-whisper sounddevice soundfile
```

On Windows, microphone access must be allowed for the terminal application.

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

Choose an input mode from the menu:

1. **Text input** - type a database question directly.
2. **Voice input** - speak a database question, review the recognized text, and confirm or cancel it.
3. **Exit** - close the application.

If the application needs more detail, answer its clarification question. You can also press `Ctrl+C` to exit.

## Safety note

`SELECT` results are capped by `MAX_RESULT_ROWS`. The executor can also run `INSERT`, `UPDATE`, and `DELETE`; these writes are enabled by default through the `ALLOW_*` settings, and DML is not confirmation-gated. The executor does not enforce a read-only transaction or apply `QUERY_TIMEOUT_SECONDS`. Use a database account with only the permissions the application needs, and disable write operations in configuration if they are not intended. Never commit API keys, database credentials, or your `.env` file.
