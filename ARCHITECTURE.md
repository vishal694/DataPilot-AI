# Architecture

This document describes the architecture implemented by the current code. The primary runtime is a command-line application that uses a LangGraph workflow, structured LLM calls through OpenRouter, and a SQLAlchemy connection to a MySQL database. The dialect manager currently supports MySQL only.

## System context

```mermaid
flowchart LR
    User[User] -->|Natural-language question and answers| CLI[CLI: src/main.py]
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
    Start([CLI receives a question]) --> Intent[Analyze intent]
    Intent --> Gate{SQL_QUERY and SELECT?}
    Gate -->|Yes| Schema[Inspect database schema]
    Gate -->|No| Reject[Return rejected status and explanation]
    Schema --> Clarify[Assess ambiguity]
    Clarify -->|Ready| Generate[Generate SQL]
    Clarify -->|Clarification required| Interrupt[Pause graph with a question]
    Interrupt --> Answer[CLI collects the user's answer]
    Answer --> Resume[Resume graph with Command]
    Resume --> Generate
    Generate --> Validate[Parse and validate SQL]
    Validate -->|Valid| Execute[Execute query]
    Execute --> Result([Return rows or execution error])
    Validate -->|Invalid; attempts remain| Retry[Pass validation error to generation]
    Retry --> Generate
    Validate -->|Invalid; retry limit reached| Failure([Return validation failure])
```

The intent node classifies the request before any database schema access. Only `intent == "SQL_QUERY"` with `operation == "SELECT"` continues. Other operations, schema requests, and general questions terminate at the rejection node with an error, `status == "rejected"`, and the classifier explanation.

The CLI starts each accepted SQL question with `attempts = 0` and a new UUID thread ID. When the clarification node interrupts, the CLI displays the question, reason, and optional choices, then resumes the same graph invocation with the user's answer. The graph creates a `final_question` by appending that answer to the original question.

The generation node increments `attempts` for each SQL generation. Invalid SQL is sent back to generation with the validation error until `MAX_SQL_RETRIES` is reached. A valid query goes to execution; a query that remains invalid at the limit goes to the failure node.

## Components and responsibilities

| Area | Responsibility |
| --- | --- |
| `src/main.py` | Reads terminal input, creates a workflow thread ID, invokes/resumes the graph, and prints results. |
| `src/graph/workflow.py` | Builds the LangGraph nodes and conditional routes. It rejects requests unless intent is `SQL_QUERY` and operation is `SELECT`, before schema inspection or SQL generation. |
| `src/graph/state.py` | Defines the optional state fields shared between graph nodes in `AgentState`, including request status. |
| `src/engines/intent_engine.py` | Uses a structured model response to classify request intent and requested operation, and identify entities, filters, aggregation, confidence, and explanation. |
| `src/engines/clarification_engine.py` | Uses the question, intent, and schema context to decide whether clarification is required. |
| `src/engines/sql_generation_engine.py` | Generates SQL and an explanation using the request, schema, intent, clarification answer, and any prior validation error. Its prompt currently requests PostgreSQL SQL, which conflicts with the MySQL validator dialect. |
| `src/engines/sql_validation_engine.py` | Parses MySQL SQL with SQLGlot, permits one `SELECT` or `UNION` statement, rejects unsafe operations, applies the configured row limit, and normalizes the SQL. |
| `src/engines/execution_engine.py` | Executes SQL on the configured SQLAlchemy engine and returns success/error, columns, row arrays, row count, and elapsed time. It fetches at most `MAX_RESULT_ROWS`. |
| `src/engines/sql_repair_engine.py` | Provides an LLM-backed SQL repair helper. It is not called by the active workflow; retries currently ask the SQL-generation engine to regenerate SQL. |
| `src/database/connection.py` | Creates the pooled SQLAlchemy engine from `DATABASE_URL`, with pool options from settings, and exposes connection test/disposal helpers. |
| `src/database/dialect_manager.py` | Validates and returns the configured SQL dialect and its generation instructions. MySQL is currently the only supported dialect. |
| `src/database/schema_inspector.py` | Reads table, column/nullability, primary-key, foreign-key, and index metadata through SQLAlchemy inspection; it does not call an LLM. |
| `src/validator/permission_validator.py` | Checks configured operation permissions and blocks destructive operations; the active SQL workflow calls it only for `SELECT`. |
| `src/validator/query_type_validator.py` | Identifies MySQL statement types as a standalone utility; it is not called by the active workflow. |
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
| `status` | Request status, including `rejected` for unsupported intent/operation combinations. |
| `schema_context` | Text description of database tables and relationships. |
| `clarification` | Structured clarification decision and any proposed question/options. |
| `clarification_answer` | Answer collected by the CLI after an interrupt. |
| `final_question` | Original question combined with the clarification answer. |
| `generated_sql` | Current SQL candidate, replaced with normalized SQL after validation. |
| `explanation` | Model-provided explanation for the SQL. |
| `validation_error` | Latest SQL validation error, or `None` after successful validation. |
| `attempts` | Number of SQL-generation attempts in this graph run. |
| `results` | Execution result containing success, columns, rows, and row count, or an execution error. |
| `error` | Rejection reason for unsupported requests or failure message when SQL retries are exhausted. |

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

The validation engine parses using SQLGlot's MySQL dialect. It accepts a single `SELECT` or `UNION`, rejects non-read query types and forbidden write/DDL nodes, checks `ALLOW_SELECT`, and returns normalized MySQL SQL. The SQL-generation prompt currently asks for PostgreSQL syntax, so generated SQL and validator dialect may conflict. If there is no limit, validation adds `MAX_RESULT_ROWS`; if a numeric limit exceeds that setting, it caps it. Invalid limits or parse failures are returned as validation errors and can trigger a generation retry. Other `ALLOW_*` settings do not enable those operations in the workflow: the active validator rejects non-`SELECT`/`UNION` statements.

The execution engine executes the validated query through the configured SQLAlchemy engine and fetches at most `MAX_RESULT_ROWS` rows. It returns column names and row values as lists, along with a row count and elapsed time. Database, disabled-execution, and invalid-input errors are returned in the result for the CLI to display. The current executor does not establish a read-only transaction or apply `QUERY_TIMEOUT_SECONDS`; those protections must not be assumed.

These controls are defense in depth, not a substitute for database authorization. Configure `DATABASE_URL` with a database identity that has only the required read permissions.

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
  test/         Tests and development/debug scripts
  main.py       Interactive CLI entry point
```

The current interface is the terminal CLI; the presence of web framework dependencies in `requirements.txt` does not mean an HTTP API is wired into this workflow.
