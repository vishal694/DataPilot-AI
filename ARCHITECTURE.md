# Architecture

This document describes the architecture implemented by the current code. The primary runtime is a command-line application that uses a LangGraph workflow, structured LLM calls through OpenRouter, and a SQLAlchemy connection to a MySQL database. The dialect manager currently supports MySQL only.

## System context

```mermaid
flowchart LR
    User[User] -->|Text question or speech| CLI[CLI: src/main.py]
    CLI -->|Text mode| TextInput[Text question]
    CLI -->|Voice mode| Recorder[Audio recorder]
    Recorder -->|16 kHz mono WAV| STT[Faster Whisper transcription]
    STT -->|Recognized text and confirmation| CLI
    TextInput -->|Natural-language question and answers| Workflow
    CLI -->|Invoke and resume| Workflow[LangGraph workflow]
    Workflow -->|Intent, clarification, SQL generation| LLMFactory[LLMFactory]
    LLMFactory -->|Structured model requests| OpenRouter[OpenRouter API]
    Workflow -->|Read table metadata and execute validated SQL| DataAccess[Database access]
    DataAccess -->|SQLAlchemy| MySQL[(MySQL database)]
    Workflow -->|Parse, validate, normalize SQL| Validator[SQLGlot validation]
    Workflow -->|Shared workflow state| State[AgentState]
    Prompts[Prompt templates] --> Engines[LLM-backed engines]
    Schemas[Pydantic response schemas] --> Engines
    Engines --> Workflow
    Settings[Environment and .env settings] --> LLMFactory
    Settings --> DataAccess
    Settings --> Workflow
```

The workflow is the coordinator. It does not contain model prompts or database parsing logic itself: those responsibilities are delegated to engines, prompt/schema definitions, and database modules.

## Request workflow

```mermaid
flowchart TD
    Start([CLI receives a text or voice request]) --> Voice{Voice mode?}
    Voice -->|Yes| Record[Record 7-second microphone input]
    Record --> Transcribe[Transcribe 16 kHz mono WAV locally]
    Transcribe --> ConfirmText[Display text and ask for confirmation]
    ConfirmText -->|Approved| Intent
    ConfirmText -->|Rejected| Cancel([Cancel voice request])
    Voice -->|No| Intent[Analyze intent]
    Intent --> Policy[Check operation policy and permissions]
    Policy -->|Allowed| Schema[Inspect database schema]
    Policy -->|Rejected| Reject[Return rejected status and reason]
    Schema --> Clarify[Assess ambiguity]
    Clarify -->|Ready| Generate[Generate SQL]
    Clarify -->|Clarification required| Interrupt[Pause graph with a question]
    Interrupt --> Answer[CLI collects the user's answer]
    Answer --> Resume[Resume graph with Command]
    Resume --> Generate
    Generate --> Validate[Parse and validate SQL]
    Validate -->|Valid; confirmation required| Confirm[Request human confirmation]
    Confirm -->|Approved| Execute[Execute query]
    Confirm -->|Rejected| Reject
    Validate -->|Valid; no confirmation required| Execute
    Execute --> Result([Return rows or execution error])
    Validate -->|Invalid; attempts remain| Retry[Pass validation error to generation]
    Retry --> Generate
    Validate -->|Invalid; retry limit reached| Failure([Return validation failure])
```

The intent node classifies requests before database schema access. The operation-policy node accepts `SQL_QUERY` and `SCHEMA_QUERY` requests for operations enabled by `ALLOW_*`; unsupported categories, disabled execution, or disallowed operations terminate with `status == "rejected"`. Before execution, validation checks that generated SQL matches the classified operation. `CREATE`, `ALTER`, `DROP`, and `TRUNCATE` are designated for confirmation, but current permission and executor restrictions mean not all can reach successful execution.

The CLI starts each accepted request with `attempts = 0` and a new UUID thread ID. Clarification and confirmation nodes interrupt the graph for user input, then resume the same invocation. The graph creates a `final_question` by appending the clarification answer to the original question.

The generation node increments `attempts` for each SQL generation. Invalid SQL is sent back to generation with the validation error until `MAX_SQL_RETRIES` is reached. A valid query goes to execution; a query that remains invalid at the limit goes to the failure node.

The CLI is the input boundary for both modes. Text mode passes the entered question directly to `run_workflow`. Voice mode delegates recording and transcription to `VoiceController`, displays the recognized text, and returns to the input menu if the user cancels or if transcription fails. Approved voice text is then passed through the same LangGraph workflow and thread/config handling as text input. Recorded audio is stored under `data/audio/`.

## Components and responsibilities

| Area | Responsibility |
| --- | --- |
| `src/main.py` | Reads terminal input, creates a workflow thread ID, invokes/resumes the graph, and prints results. |
| `src/voice/voice_controller.py` | Coordinates microphone capture, speech-to-text transcription, and the voice-request result returned to the CLI. |
| `src/voice/audio_recorder.py` | Records mono 16 kHz WAV audio with `sounddevice`, writes it to `data/audio/`, and validates recording duration. |
| `src/voice/speech_to_text.py` | Lazy-loads Faster Whisper and transcribes WAV files into English text using CPU/integer-quantized model settings. |
| `src/voice/voice_config.py` | Defines audio format, recording limits, Whisper model/device settings, and the project audio directory. |
| `src/graph/workflow.py` | Builds the LangGraph nodes and conditional routes for intent classification, operation policy, clarification, generation, validation, confirmation, execution, and rejection. |
| `src/graph/state.py` | Defines the optional state fields shared between graph nodes in `AgentState`, including operation policy, confirmation, execution errors, and request status. |
| `src/engines/intent_engine.py` | Uses a structured model response to classify request intent and requested operation, and identify entities, filters, aggregation, confidence, and explanation. |
| `src/engines/clarification_engine.py` | Uses the question, intent, and schema context to decide whether clarification is required. |
| `src/engines/sql_generation_engine.py` | Generates SQL and an explanation using the request, schema, intent, clarification answer, and any prior validation error. Its prompt currently requests PostgreSQL SQL, which conflicts with the MySQL validator dialect. |
| `src/engines/sql_validation_engine.py` | Parses one MySQL statement, identifies its operation, checks operation permissions and dangerous constructs, caps `SELECT` results, and requires `WHERE` for `UPDATE` and `DELETE`. |
| `src/engines/execution_engine.py` | Executes `SELECT`, `INSERT`, `UPDATE`, and `DELETE` in a SQLAlchemy transaction. It bounds fetched `SELECT` rows and returns affected-row counts for DML; other operations are rejected as unsupported. |
| `src/engines/sql_repair_engine.py` | Provides an LLM-backed SQL repair helper. It is not called by the active workflow; retries currently ask the SQL-generation engine to regenerate SQL. |
| `src/database/connection.py` | Creates the pooled SQLAlchemy engine from `DATABASE_URL`, with pool options from settings, and exposes connection test/disposal helpers. |
| `src/database/dialect_manager.py` | Validates and returns the configured SQL dialect and its generation instructions. MySQL is currently the only supported dialect. |
| `src/database/schema_inspector.py` | Reads table, column/nullability, primary-key, foreign-key, and index metadata through SQLAlchemy inspection; it does not call an LLM. |
| `src/validator/permission_validator.py` | Checks configured operation permissions and blocks `DROP`/`TRUNCATE`; used by validation and execution. |
| `src/validator/query_type_validator.py` | Identifies MySQL statement types; used to compare requested and generated operations and by the execution engine. |
| `src/core/llm.py` | Creates cached `ChatOpenAI` clients configured for OpenRouter and exposes structured-output clients. |
| `src/prompts/templates.py` | Holds the intent-classification, clarification, and SQL-generation prompt templates. |
| `src/schemas/ai_schemas.py` | Defines Pydantic response schemas for intent, clarification, and SQL generation. Intent results constrain intent categories and operation names. |
| `src/config/settings.py` | Loads required and optional settings from the environment and root `.env` file. |

`src/config/config.py` is a second settings implementation, but the active workflow imports `config.settings`. The files under `src/agents/`, `src/services/`, and `src/utils/` are currently empty and are not part of the active request path.

## Workflow state

`AgentState` is a `TypedDict` with optional fields. Nodes return partial updates that LangGraph merges into the shared state.

| Field | Purpose |
| --- | --- |
| `question` | Original user question. |
| `intent` | Structured intent analysis result, including request category and operation. |
| `operation` | Normalized operation selected by policy and checked against generated SQL. |
| `policy_error` | Reason an intent or operation was rejected by the policy node. |
| `schema_context` | Text description of database tables and relationships. |
| `clarification` | Structured clarification decision and any proposed question/options. |
| `clarification_answer` | Answer collected by the CLI after an interrupt. |
| `final_question` | Original question combined with the clarification answer. |
| `generated_sql` | Current SQL candidate, replaced with normalized SQL after validation. |
| `explanation` | Model-provided explanation for the SQL. |
| `validation_error` | Latest SQL validation error, or `None` after successful validation. |
| `confirmation_status` | Whether a confirmation-gated operation was approved or rejected. |
| `attempts` | Number of SQL-generation attempts in this graph run. |
| `results` | Execution result containing success, columns/rows or affected-row count, and elapsed time. |
| `execution_error` | Execution failure reason. |
| `status` | Request outcome such as `processing`, `rejected`, `completed`, `execution_failed`, or `validation_failed`. |
| `error` | Rejection or validation failure message. |

The graph uses LangGraph's in-memory `MemorySaver`. The CLI generates a new thread ID for each submitted question, so the current implementation does not provide durable checkpoint storage or conversation continuity between separate questions.

## LLM and configuration flow

`IntentEngine`, `ClarificationEngine`, and `SQLGenerationEngine` build LangChain prompt/model chains. Each asks `LLMFactory` for a structured-output model using the corresponding Pydantic schema. `LLMFactory` configures the OpenRouter API endpoint and caches model clients.

Required settings:

- `OPENROUTER_API_KEY`
- `OPENROUTER_BASE_URL`
- `OPENROUTER_MODEL_DEFAULT`
- `DATABASE_URL`
- `DATABASE_TYPE`

Optional settings defined in `src/config/settings.py` include per-stage model names (`OPENROUTER_MODEL_INTENT`, `OPENROUTER_MODEL_CLARIFICATION`, `OPENROUTER_MODEL_SQL`, and `OPENROUTER_MODEL_REPAIR`), `SQL_DIALECT` (currently `mysql` only), LangSmith variables, connection-pool options, and execution/validation/result options.

The current retry path calls the SQL-generation engine again with the validation error; it does not invoke `SQLRepairEngine`. Several settings, including `ENABLE_SQL_REPAIR`, `ENABLE_SQL_VALIDATION`, `ALLOW_MULTIPLE_STATEMENTS`, and `QUERY_TIMEOUT_SECONDS`, are defined but do not alter the active workflow. `DATABASE_TYPE` and `OPENROUTER_BASE_URL` are required by settings, but neither currently selects/configures a service at runtime: the dialect manager reads `SQL_DIALECT`, and `LLMFactory` hardcodes the OpenRouter endpoint.

## SQL validation and execution boundaries

The validation engine parses one statement using SQLGlot's MySQL dialect, identifies the operation, checks configured permissions, rejects unsafe constructs, and returns normalized SQL. It applies `MAX_RESULT_ROWS` to `SELECT`, and requires a `WHERE` clause for `UPDATE` and `DELETE`. The SQL-generation prompt currently asks for PostgreSQL syntax, so generated SQL and validator dialect may conflict. Invalid operations, limits, or parse failures are returned as validation errors and can trigger a generation retry.

The policy layer recognizes `SELECT`, `SHOW`, `INSERT`, `UPDATE`, `DELETE`, `CREATE`, `ALTER`, `DROP`, and `TRUNCATE`, subject to `ENABLE_QUERY_EXECUTION` and their `ALLOW_*` settings. Only `SELECT`, `INSERT`, `UPDATE`, and `DELETE` are implemented in the executor. `SHOW`, `CREATE`, and `ALTER` fail as unsupported during execution; `DROP` and `TRUNCATE` are blocked by `PermissionValidator`, even if their corresponding settings are enabled. Schema-changing operations are designated for confirmation, but confirmation alone does not add executor support.

The execution engine runs supported statements in a SQLAlchemy transaction. It fetches at most `MAX_RESULT_ROWS` for `SELECT` and returns affected-row counts for `INSERT`, `UPDATE`, and `DELETE`. Database, disabled-execution, and invalid-input errors are returned for display. It does not enforce a read-only transaction or apply `QUERY_TIMEOUT_SECONDS`; DML writes are enabled by default. Configure database grants and `ALLOW_*` settings to enforce least privilege.

These controls are defense in depth, not a substitute for database authorization. Configure `DATABASE_URL` with an identity limited to the exact operations the application needs; use read-only grants if write operations are disabled.

## Source layout

```text
src/
  config/       Settings loaded by the runtime
  core/         OpenRouter-backed LLM factory
  database/     SQLAlchemy connection, dialect selection, and schema inspection
  engines/      Intent, clarification, SQL generation, validation, repair helper, execution
  graph/        LangGraph workflow and shared state
  prompts/      Prompt templates
  schemas/      Structured Pydantic response schemas
  validator/    Standalone query-type and permission validation helpers
  voice/        Microphone recording and local speech-to-text
  test/         Tests and development/debug scripts
  main.py       Interactive CLI entry point
```

The current interface is the terminal CLI; the presence of web framework dependencies in `requirements.txt` does not mean an HTTP API is wired into this workflow.
