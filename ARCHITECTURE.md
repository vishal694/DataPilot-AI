# Architecture

This document describes the architecture implemented by the current code. The primary runtime is a command-line application that uses a LangGraph workflow, structured LLM calls through OpenRouter, and a SQLAlchemy connection to a PostgreSQL database.

## System context

```mermaid
flowchart LR
    User[User] -->|Natural-language question and answers| CLI[CLI: src/main.py]
    CLI -->|Invoke and resume| Workflow[LangGraph workflow]
    Workflow -->|Intent, clarification, SQL generation| LLMFactory[LLMFactory]
    LLMFactory -->|Structured model requests| OpenRouter[OpenRouter API]
    Workflow -->|Read table metadata and execute validated SQL| DataAccess[Database access]
    DataAccess -->|SQLAlchemy| PostgreSQL[(PostgreSQL database)]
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
    Intent --> Schema[Inspect database schema]
    Schema --> Clarify[Assess ambiguity]
    Clarify -->|Ready| Generate[Generate PostgreSQL SQL]
    Clarify -->|Clarification required| Interrupt[Pause graph with a question]
    Interrupt --> Answer[CLI collects the user's answer]
    Answer --> Resume[Resume graph with Command]
    Resume --> Generate
    Generate --> Validate[Parse and validate SQL]
    Validate -->|Valid| Execute[Execute in read-only transaction]
    Execute --> Result([Return rows or execution error])
    Validate -->|Invalid; attempts remain| Retry[Pass validation error to generation]
    Retry --> Generate
    Validate -->|Invalid; retry limit reached| Failure([Return validation failure])
```

The CLI starts each question with `attempts = 0` and a new UUID thread ID. When the clarification node interrupts, the CLI displays the question, reason, and optional choices, then resumes the same graph invocation with the user's answer. The graph creates a `final_question` by appending that answer to the original question.

The generation node increments `attempts` for each SQL generation. Invalid SQL is sent back to generation with the validation error until `MAX_SQL_RETRIES` is reached. A valid query goes to execution; a query that remains invalid at the limit goes to the failure node.

## Components and responsibilities

| Area | Responsibility |
| --- | --- |
| `src/main.py` | Reads terminal input, creates a workflow thread ID, invokes/resumes the graph, and prints results. |
| `src/graph/workflow.py` | Builds the LangGraph nodes and conditional routes for intent, schema, clarification, generation, validation, execution, and failure. |
| `src/graph/state.py` | Defines the optional state fields shared between graph nodes in `AgentState`. |
| `src/engines/intent_engine.py` | Uses a structured model response to identify intent, entities, filters, and aggregation. |
| `src/engines/clarification_engine.py` | Uses the question, intent, and schema context to decide whether clarification is required. |
| `src/engines/sql_generation_engine.py` | Generates SQL and an explanation using the request, schema, intent, clarification answer, and any prior validation error. |
| `src/engines/sql_validation_engine.py` | Parses SQL with SQLGlot, enforces the supported statement shape and row limit, and normalizes the SQL to PostgreSQL dialect. |
| `src/engines/execution_engine.py` | Executes validated SQL in a read-only transaction with a statement timeout and bounded result fetch. |
| `src/database/connection.py` | Creates the SQLAlchemy engine from `DATABASE_URL`. |
| `src/database/schema_inspector.py` | Reads table, column, primary-key, and foreign-key metadata through SQLAlchemy inspection; it does not call an LLM. |
| `src/core/llm.py` | Creates cached `ChatOpenAI` clients configured for OpenRouter and exposes structured-output clients. |
| `src/prompts/templates.py` | Holds the intent, clarification, and SQL-generation prompt templates. |
| `src/schemas/ai_schemas.py` | Defines Pydantic response schemas for intent, clarification, and SQL generation. |
| `src/config/settings.py` | Loads required and optional settings from the environment and root `.env` file. |

`src/config/config.py` is a second settings implementation, but the active workflow imports `config.settings`. The files under `src/agents/`, `src/services/`, and `src/utils/` are currently empty and are not part of the active request path.

## Workflow state

`AgentState` is a `TypedDict` with optional fields. Nodes return partial updates that LangGraph merges into the shared state.

| Field | Purpose |
| --- | --- |
| `question` | Original user question. |
| `intent` | Structured intent analysis result. |
| `schema_context` | Text description of database tables and relationships. |
| `clarification` | Structured clarification decision and any proposed question/options. |
| `clarification_answer` | Answer collected by the CLI after an interrupt. |
| `final_question` | Original question combined with the clarification answer. |
| `generated_sql` | Current SQL candidate, replaced with normalized SQL after validation. |
| `explanation` | Model-provided explanation for the SQL. |
| `validation_error` | Latest SQL validation error, or `None` after successful validation. |
| `attempts` | Number of SQL-generation attempts in this graph run. |
| `results` | Execution result containing success, columns, rows, and row count, or an execution error. |
| `error` | Workflow-level failure message when retries are exhausted. |

The graph uses LangGraph's in-memory `MemorySaver`. The CLI generates a new thread ID for each submitted question, so the current implementation does not provide durable checkpoint storage or conversation continuity between separate questions.

## LLM and configuration flow

`IntentEngine`, `ClarificationEngine`, and `SQLGenerationEngine` build LangChain prompt/model chains. Each asks `LLMFactory` for a structured-output model using the corresponding Pydantic schema. `LLMFactory` configures the OpenRouter API endpoint and caches model clients.

Required settings:

- `OPENROUTER_API_KEY`
- `OPENROUTER_MODEL_DEFAULT`
- `DATABASE_URL`

Optional settings defined in `src/config/settings.py` include per-stage model names (`OPENROUTER_MODEL_INTENT`, `OPENROUTER_MODEL_CLARIFICATION`, `OPENROUTER_MODEL_SQL`, and `OPENROUTER_MODEL_REPAIR`), LangSmith variables, `MAX_SQL_RETRIES`, `MAX_RESULT_ROWS`, and `QUERY_TIMEOUT_SECONDS`.

The current retry path calls the SQL-generation engine again with the validation error; it does not invoke a separate repair engine. Although `OPENROUTER_MODEL_REPAIR` is defined as a setting, no active workflow stage requests the `repair` model role.

## SQL validation and execution boundaries

The validation engine parses using SQLGlot's PostgreSQL dialect. It accepts a single `SELECT` or `UNION`, rejects non-read query types and forbidden write/DDL nodes, and returns PostgreSQL-normalized SQL. If there is no limit, it adds `MAX_RESULT_ROWS`; if a numeric limit exceeds that setting, it caps it. Invalid limits or parse failures are returned as validation errors and can trigger a generation retry.

The execution engine opens a transaction, marks it read-only, sets PostgreSQL's transaction-local `statement_timeout`, executes the validated query, and fetches at most `MAX_RESULT_ROWS` rows. Database exceptions are returned as execution errors for the CLI to display.

These controls are defense in depth, not a substitute for database authorization. Configure `DATABASE_URL` with a database identity that has only the required read permissions.

## Source layout

```text
src/
  config/       Settings loaded by the runtime
  core/         OpenRouter-backed LLM factory
  database/     SQLAlchemy connection and schema inspection
  engines/      Intent, clarification, SQL generation, validation, execution
  graph/        LangGraph workflow and shared state
  prompts/      Prompt templates
  schemas/      Structured Pydantic response schemas
  test/         Tests and development/debug scripts
  main.py       Interactive CLI entry point
```

The current interface is the terminal CLI; the presence of web framework dependencies in `requirements.txt` does not mean an HTTP API is wired into this workflow.
