# AutomateFlow — AI-Powered Workflow Automation Platform

## About the Project

AutomateFlow is an AI-powered visual workflow automation platform inspired by tools such as n8n and Zapier. It enables users to create, configure, execute and manage automated workflows using a drag-and-drop visual interface.

The platform combines a custom Python workflow execution engine with an AI Copilot powered by Google Gemini. Users can create workflows manually or generate them from natural-language instructions.

AutomateFlow supports external API integration, email automation, data transformation, conditional branching, AI-powered operations, persistent background execution, automatic retries, execution recovery and human-approved AI corrections.

The workflow execution engine was developed from scratch without embedding existing automation engines.

**GitHub Repository:** https://github.com/Nikhilkumar3065/automateflow

## Main Features

### Authentication and User Management

- User registration, login and logout.
- Token-based authentication using Django REST Framework.
- Protected frontend routes and backend APIs.
- User-specific workflows, credentials, executions and stored records.
- Owner-based access control.
- Dashboard displaying workflow and execution statistics.

### Visual Workflow Editor

- Interactive drag-and-drop canvas using React Flow.
- Node palette containing three triggers and six action types.
- Visual node connections and configuration.
- Node repositioning and deletion.
- Edge creation and deletion.
- Canvas zoom, pan and fit-view controls.
- Conditional branching and workflow joins.
- Duplicate connection and cycle prevention.
- Persistent node positions.
- Unsaved-change protection.
- Advanced JSON editor.
- Workflow validation before saving and activation.

### Workflow Triggers

| Trigger | Description |
|---|---|
| Manual Trigger | Executes workflows using manually supplied sample input |
| Webhook Trigger | Executes workflows when an external HTTP request is received |
| Schedule Trigger | Automatically executes workflows at configured intervals |

### Workflow Action Nodes

| Action | Description |
|---|---|
| HTTP Request | Communicates with external REST APIs |
| Send Email | Sends test emails through local Mailpit |
| Save Record | Stores structured data in database collections |
| Condition | Evaluates conditions and selects true or false branches |
| Transform | Maps and transforms data from previous nodes |
| AI Action | Performs AI-powered text and structured data operations |

### AI Action Operations

| Operation | Description |
|---|---|
| Classify | Classifies input into predefined categories |
| Extract | Extracts structured information from text |
| Summarize | Generates concise summaries |
| Write | Generates text using natural-language instructions |

AI responses are validated using structured output schemas and Pydantic.

### Visual Data Picker

- Select outputs from previous workflow nodes.
- Support nested dictionaries and list indexes.
- Preserve numeric, boolean and other supported data types.
- Insert dynamic references into node configurations.
- Display expected and observed output fields.
- Warn about branch-dependent data availability.
- Detect missing or unavailable references.
- Automatically invalidate outdated test outputs.

Example data reference:

`{{start.message}}`

### Individual Node Testing

Users can test individual nodes before executing the complete workflow.

The interface displays:

- Execution status.
- Resolved input.
- Sanitized output.
- Execution duration.
- Error information.
- AI token usage and estimated cost.

Storage testing previews records without permanently saving them.

### Workflow Version Management

- Immutable workflow versions.
- Sequential version numbering.
- Version change summaries.
- Historical version inspection.
- Draft saving.
- Undo and version restoration.
- Workflow activation and deactivation.
- Separate latest and active version indicators.
- Execution pinned to the accepted workflow version.

Restoring an earlier version creates a new draft without modifying historical versions.

Saving a draft does not automatically change the active workflow.

## AI Copilot

AutomateFlow uses Google Gemini to assist users in creating, understanding and correcting workflows.

**AI Model:** `gemini-3.5-flash-lite`

**API:** Google Gemini Interactions API

### Generate Workflow

Users describe an automation requirement in plain English, and Gemini generates a structured workflow definition containing nodes, connections, configurations and data references.

Example instruction:

> When a customer submits a contact form, classify the message as sales or support. Send sales enquiries to a test email inbox and save support enquiries in a database collection.

The generated workflow can be applied to the visual canvas, edited, validated, saved and activated.

### Explain Workflow

The Copilot explains the selected workflow, including:

- Trigger behavior.
- Individual node responsibilities.
- Data flow and transformation.
- Conditional branching.
- External actions.
- Expected outputs.
- Assumptions and warnings.

### Explain Failure

The Copilot analyzes failed executions using sanitized execution evidence and identifies likely causes and suitable corrective actions.

### Suggest Fix

Gemini can propose validated workflow corrections based on supported execution failures.

Current repair support focuses on confirmed missing-reference problems in Transform and Save Record configurations.

Example:

Incorrect reference:

`{{start.mesage}}`

Corrected reference:

`{{start.message}}`

### Accept or Reject Fix

Users retain control over AI-generated corrections.

- Accept Fix creates a new immutable draft version.
- Reject Fix leaves the workflow unchanged.
- Existing active versions and execution history are preserved.
- Accepted corrections require manual activation before execution.
- Duplicate proposal acceptance is prevented.

AI-generated workflows and corrections are never automatically activated.

## Custom Workflow Execution Engine

AutomateFlow implements its own Python-based workflow execution engine.

The engine supports:

- Directed acyclic graph validation.
- Dependency-based node execution.
- Dynamic input resolution.
- Conditional branching and joins.
- Persistent workflow execution.
- Background worker processing.
- Database-backed scheduling.
- Execution checkpoints.
- Individual step attempts.
- Execution deadlines.
- Failure classification.
- Automatic and manual retries.
- Interrupted execution recovery.

The frontend is responsible for workflow creation and visualization, while the Python engine performs actual workflow execution.

### Execution Flow

```text
Workflow Trigger
       |
       v
Persistent Workflow Run
       |
       v
Background Worker
       |
       v
Load Active Workflow Version
       |
       v
Resolve Node Dependencies
       |
       v
Execute Node and Save Result
       |
       v
Persist Execution Checkpoint
       |
       v
Continue Remaining Nodes
       |
       v
Success / Retry / Failure
```

## Reliability Features

### Automatic Retry and Exponential Backoff

Eligible temporary failures are retried automatically.

Default retry behavior:

| Attempt | Example Result | Action |
|---|---|---|
| Attempt 1 | HTTP 503 | Retry after 2 seconds |
| Attempt 2 | HTTP 503 | Retry after 4 seconds |
| Attempt 3 | HTTP 200 | Continue workflow |

Retry timestamps are persisted in the database, allowing the worker to process other workflows during backoff.

Previously successful nodes are not unnecessarily repeated.

### Manual Retry from Failed Step

Users can retry eligible failed executions directly from Run Details.

Manual retry preserves:

- Original execution ID.
- Pinned workflow version.
- Completed steps.
- Previous outputs.
- Historical attempts.
- Branch decisions.
- Execution deadline.
- Cumulative AI usage.

One bounded additional retry cycle is supported.

### Webhook Idempotency

Duplicate webhook delivery is prevented using stable event identifiers, normalized JSON payloads and SHA-256 hashing.

| Request | Response |
|---|---|
| First event | HTTP 202 Accepted |
| Duplicate event with identical payload | HTTP 200 OK |
| Same event key with different payload | HTTP 409 Conflict |

The webhook endpoint supports the `Idempotency-Key` header.

### Worker Restart Recovery

The background worker uses persistent execution checkpoints, ownership leases and heartbeat renewal.

If a worker stops unexpectedly, another worker can recover eligible interrupted executions after the ownership lease expires.

Completed nodes are preserved, and unsafe external operations are not blindly repeated.

Storage uniqueness constraints and transactions prevent duplicate stored records.

## Security

- Fernet encryption for stored credentials.
- Protected runtime checkpoint encryption.
- Owner-based access control.
- Secret redaction in execution history and API responses.
- Protection of API keys, passwords and authentication tokens.
- Webhook token protection.
- Server-side request forgery protection.
- Private-network and unsafe destination restrictions.
- HTTP request timeout and response size limits.
- Safe credential injection.
- Structured AI response validation.
- Persistent AI spending controls.
- Human approval of AI-proposed corrections.
- Local Mailpit email delivery.
- PostgreSQL transaction and concurrency protection.

Credentials are stored separately from workflow definitions and are not intentionally included in Gemini prompts.

No real customer emails are sent during the provided demonstrations.

## Execution Limits

| Configuration | Default Value |
|---|---:|
| Maximum workflow nodes | 30 |
| Maximum automatic attempts per step | 3 |
| Maximum manual retry cycles | 1 |
| Maximum additional attempts per manual cycle | 3 |
| Maximum workflow execution duration | 300 seconds |
| Maximum HTTP timeout | 15 seconds |
| Maximum AI calls per workflow run | 10 |
| Maximum AI output tokens per request | 2,048 |
| Estimated AI spending limit per workflow run | USD 0.10 |
| Worker ownership lease | 60 seconds |
| Worker heartbeat interval | Approximately 20 seconds |
| Automatic Copilot correction attempts | 1 |

AI usage reservations are persisted before provider requests. Available provider usage metadata is recorded after execution.

Retries and recovery do not reset cumulative AI spending.

## Execution History and Stored Records

The Run History and Run Details pages provide visibility into workflow execution.

Available information includes:

- Workflow name and version.
- Execution status.
- Trigger type.
- Current and failed nodes.
- Completed node count.
- Step inputs and outputs.
- Execution duration.
- Individual attempt duration.
- Failed and interrupted attempts.
- Skipped nodes.
- Retry and recovery information.
- Execution deadlines.
- AI calls and token usage.
- Estimated AI spending.
- Sanitized error messages.

Active executions are refreshed automatically through frontend polling.

The Records page displays stored workflow data with collection filtering and links to the corresponding executions.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming and workflow execution |
| Django | Backend framework |
| Django REST Framework | REST APIs and authentication |
| React | Frontend development |
| Vite | Frontend development server and build |
| React Flow | Visual workflow editor |
| PostgreSQL | Primary relational database |
| Neon | Hosted PostgreSQL database |
| SQLite | Local development and isolated testing |
| Psycopg | PostgreSQL database connection |
| Google Gemini | AI actions and Copilot |
| Gemini Interactions API | AI communication |
| Pydantic | Structured response validation |
| Requests | HTTP API communication |
| Fernet | Encryption |
| Mailpit | Local email testing |
| Axios | Frontend API communication |
| React Router | Frontend navigation |
| Lucide React | Interface icons |
| Git and GitHub | Version control |

## System Architecture

```text
                User
                  |
                  v
      React + React Flow Frontend
                  |
                  v
           Django REST APIs
                  |
       +----------+----------+
       |                     |
       v                     v
   PostgreSQL           AI Copilot
       |                     |
       |                     v
       |               Google Gemini
       |
       v
Background Worker and Scheduler
       |
       v
Custom Python Execution Engine
       |
       +-- HTTP Requests
       +-- Mailpit Email
       +-- Database Storage
       +-- Conditions
       +-- Data Transformation
       +-- Gemini AI Actions
```

## Project Structure

```text
AutomateFlow/
|
|-- backend/
|   |-- accounts/
|   |-- automateflow/
|   |-- copilot/
|   |-- credentials/
|   |-- engine/
|   |   |-- steps/
|   |   |-- executor.py
|   |   |-- validator.py
|   |   |-- graph.py
|   |   |-- data_mapper.py
|   |   |-- retry.py
|   |   |-- recovery.py
|   |   |-- scheduler.py
|   |   |-- redactor.py
|   |-- executions/
|   |-- workflows/
|   |-- tests/
|   |-- manage.py
|   |-- requirements.txt
|
|-- frontend/
|   |-- src/
|   |   |-- components/
|   |   |-- pages/
|   |   |-- hooks/
|   |   |-- services/
|   |-- tests/
|   |-- package.json
|
|-- examples/
|-- benchmarks/
|   |-- prompts.json
|   |-- run_benchmark.py
|   |-- results.json
|
|-- tools/
|   |-- reliability_server.py
|
|-- .env.example
|-- .gitignore
|-- start.py
|-- README.md
|-- DESIGN.md
|-- EVALS.md
|-- DEMO.md
```

## Database Models

| Model | Purpose |
|---|---|
| User | Stores authenticated user information |
| Workflow | Stores workflow metadata and activation state |
| WorkflowVersion | Stores immutable node and edge definitions |
| WorkflowRun | Stores workflow execution state and progress |
| StepRun | Stores individual node execution attempts |
| Credential | Stores encrypted application credentials |
| WebhookEvent | Tracks accepted webhook events and duplicate prevention |
| Schedule | Stores workflow scheduling information |
| StoredRecord | Stores data produced by Storage nodes |
| CopilotCall | Tracks Copilot requests, usage and spending |
| FixProposal | Stores AI-proposed workflow corrections and approval status |

## Installation and Setup

### Prerequisites

- Python 3.11 or compatible version.
- Node.js and npm.
- Git.
- PostgreSQL database or Neon account.
- Gemini API key.
- Mailpit.

SQLite can also be used for local development without configuring PostgreSQL.

Docker is not required.

The following setup commands are intended for Windows PowerShell.

### 1. Clone the Repository

```powershell
git clone https://github.com/Nikhilkumar3065/automateflow.git
cd automateflow
```

### 2. Set Up the Backend

```powershell
cd backend

python -m venv venv

.\venv\Scripts\Activate.ps1

python -m pip install --upgrade pip

pip install -r requirements.txt

cd ..
```

### 3. Configure Environment Variables

Create a `.env` file in the project root using the provided template.

```powershell
Copy-Item .env.example .env
```

Generate a Django secret key:

```powershell
.\backend\venv\Scripts\python.exe -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Generate a Fernet encryption key:

```powershell
.\backend\venv\Scripts\python.exe -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Configure the generated keys and database credentials in `.env`.

Example PostgreSQL configuration:

```env
DJANGO_SECRET_KEY=your_generated_django_secret_key
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

DB_ENGINE=postgresql
DB_NAME=your_database_name
DB_USER=your_database_user
DB_PASSWORD=your_database_password
DB_HOST=your_database_host
DB_PORT=5432
DB_SSLMODE=require

GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-3.5-flash-lite

FERNET_KEY=your_generated_fernet_key

EMAIL_HOST=127.0.0.1
EMAIL_PORT=1025
DEFAULT_FROM_EMAIL=automateflow@example.test

MAX_WORKFLOW_NODES=30
MAX_STEP_ATTEMPTS=3
MAX_RUN_SECONDS=300
MAX_HTTP_TIMEOUT=15
MAX_AI_CALLS=10
MAX_AI_OUTPUT_TOKENS=2048
MAX_AI_COST=0.10
```

Use `.env.example` as the reference for the complete supported environment configuration.

For SQLite development, set:

```env
DB_ENGINE=sqlite
```

Never commit the actual `.env` file to GitHub.

Retain the Fernet key securely because changing it can prevent previously encrypted data from being decrypted.

### 4. Apply Database Migrations

After verifying the intended database configuration:

```powershell
cd backend

.\venv\Scripts\Activate.ps1

python manage.py check

python manage.py migrate

cd ..
```

### 5. Set Up the Frontend

```powershell
cd frontend

npm ci

cd ..
```

### 6. Set Up Mailpit

Download Mailpit from its official repository:

https://github.com/axllent/mailpit

Place the Windows executable at:

```text
tools/mailpit/mailpit.exe
```

The executable is excluded from version control.

Mailpit provides a safe local email testing environment.

## One-Command Startup

After completing the installation, environment configuration and migrations, run from the project root:

```powershell
python start.py
```

The launcher starts:

- Django backend.
- React frontend.
- Background worker.
- Workflow scheduler.
- Mailpit email service.

It checks required configuration, dependencies, available ports and database migration status.

Press `Ctrl+C` to shut down the launched services.

### Application URLs

| Service | URL |
|---|---|
| AutomateFlow Frontend | http://localhost:5173/ |
| Django Backend | http://127.0.0.1:8000/ |
| Mailpit Inbox | http://127.0.0.1:8025/ |

## Running Services Manually

The application can also be started using separate terminals.

### Django Backend

```powershell
cd backend
.\venv\Scripts\Activate.ps1
python manage.py runserver
```

### React Frontend

```powershell
cd frontend
npm run dev
```

### Background Worker

```powershell
cd backend
.\venv\Scripts\Activate.ps1
python manage.py run_worker
```

### Mailpit

From the project root:

```powershell
.\tools\mailpit\mailpit.exe --smtp 127.0.0.1:1025 --listen 127.0.0.1:8025 --disable-version-check
```

## How to Use AutomateFlow

1. Open the frontend application.
2. Register or log in.
3. Open the Workflows page.
4. Create a workflow.
5. Add a trigger and required action nodes.
6. Connect the nodes.
7. Configure node inputs and data references.
8. Test individual nodes.
9. Validate the workflow.
10. Save a draft version.
11. Activate the selected version.
12. Execute the workflow using its configured trigger.
13. View execution progress in Run History.
14. Inspect saved data in Records.

Alternatively, describe the desired automation in the Copilot panel and apply the AI-generated workflow to the canvas.

## Example Workflows

Five complete workflow examples are available in the `examples/` directory.

| File | Description |
|---|---|
| contact_classifier.json | Classifies customer enquiries and routes sales to Mailpit and support to database storage |
| scheduled_api.json | Automatically fetches public API data and stores transformed results |
| customer_email.json | Extracts customer information, summarizes messages and generates reply drafts |
| retry_demo.json | Demonstrates HTTP failures followed by successful automatic retry |
| copilot_workflow.json | Demonstrates a complete workflow generated by Gemini |

All five examples passed backend validation and live integration verification.

### Loading an Example

From the project root, copy an example definition:

```powershell
Get-Content -Raw .\examples\contact_classifier.json | Set-Clipboard
```

In the application:

1. Create a new workflow.
2. Open Advanced JSON.
3. Paste the copied definition.
4. Apply the definition to the canvas.
5. Validate and save the workflow.
6. Activate the saved version.
7. Execute using the configured trigger.

Refer to `examples/README.md` for example-specific inputs and configuration.

## Reliability Demonstrations

A controlled HTTP server is provided for retry and recovery demonstrations.

```powershell
.\backend\venv\Scripts\python.exe -u .\tools\reliability_server.py
```

The server listens on:

```text
http://127.0.0.1:8998/
```

| Endpoint | Behavior |
|---|---|
| /retry | First two requests fail, subsequent requests succeed |
| /fail | Always returns HTTP 503 |
| /slow | Delays the first GET request |
| /write | Demonstrates uncertain external write completion |

To enable the controlled local demonstration endpoints, set:

```powershell
$env:AUTOMATEFLOW_RELIABILITY_DEMO = "1"
```

Set the flag before starting the application and worker.

This configuration is intended only for local demonstrations. Normal private-network restrictions remain enabled when the flag is absent.

## Automated Testing

### Backend Regression Tests

Use an isolated SQLite database for routine regression testing.

```powershell
cd backend
.\venv\Scripts\Activate.ps1

$previousEngine = $env:DB_ENGINE

try {
    $env:DB_ENGINE = "sqlite"
    python manage.py test --noinput
}
finally {
    if ($null -eq $previousEngine) {
        Remove-Item Env:DB_ENGINE -ErrorAction SilentlyContinue
    }
    else {
        $env:DB_ENGINE = $previousEngine
    }
}
```

PostgreSQL concurrency tests require a separate isolated PostgreSQL test environment.

Do not execute destructive database tests against the existing application database.

### Django Verification

```powershell
python manage.py check

python manage.py makemigrations --check --dry-run
```

### Frontend Testing

From the frontend directory:

```powershell
node --test

npm run lint

npm run build
```

## Evaluation Results

### Automated Verification

| Verification | Result |
|---|---|
| PostgreSQL regression tests | 212/212 passed |
| SQLite regression tests | 201 passed, 11 expected skips |
| PostgreSQL concurrency tests | 11/11 passed |
| Frontend tests | 9/9 passed |
| Django system check | Passed |
| Migration verification | Passed |
| React production build | Passed |
| Frontend lint | Passed |
| One-command startup | Verified |
| Required example workflows | 5/5 verified |

Actual integration testing also verified automatic retries, duplicate webhook prevention, manual retry, worker process interruption, execution recovery, Mailpit delivery, AI-generated workflows and human-approved AI corrections.

PostgreSQL concurrency verification was performed using an isolated PostgreSQL 17.12 environment.

### AI Copilot Benchmark

The Copilot was evaluated using 15 predefined natural-language prompts covering simple, branching, multi-action and vague automation instructions.

| Metric | Actual Result | Target |
|---|---:|---:|
| Prompts attempted | 15/15 | 15/15 |
| Schema-valid outputs | 13/15 | — |
| Valid and runnable workflows | 8/15 | 13/15 |
| Functionally correct workflows | 7/15 | 11/15 |

The benchmark targets were not achieved. Five vague prompts returned clarification requests instead of executable workflows.

All unsuccessful results were preserved without manually correcting generated definitions or replacing failed prompts.

### Benchmark AI Usage

| Metric | Result |
|---|---|
| Gemini model | gemini-3.5-flash-lite |
| Reported input tokens | 10,641 |
| Reported output tokens | 6,192 |
| Estimated usage cost | USD 0.018683 |
| Failed-call reservation | USD 0.006915 |
| Combined budget accounting | USD 0.025598 |

These figures cover the recorded benchmark and associated live example evaluation, not all development requests.

Detailed evaluation methodology, test evidence, integration results and limitations are available in `EVALS.md`.

## Design Decisions

- A custom Python execution engine provides direct control over workflow execution and recovery.
- PostgreSQL provides persistent storage, transactions and concurrency protection.
- React Flow provides visual editing without controlling backend execution.
- Database-backed background processing avoids additional queue infrastructure.
- Immutable versions preserve execution consistency and historical definitions.
- Persistent checkpoints enable recovery without unnecessarily repeating completed steps.
- Gemini structured outputs and backend validation restrict AI-generated workflow definitions.
- Human approval prevents automatic application of AI-proposed changes.
- Fernet encryption and secret redaction protect sensitive information.
- Mailpit provides safe email testing without contacting real customers.

## Known Limitations

- Gemini availability and response quality depend on the external AI provider.
- Ambiguous instructions may require clarification before generating runnable workflows.
- Automatic AI repair focuses on supported missing-reference corrections.
- Estimated AI costs may differ from actual provider billing.
- External HTTP writes and SMTP operations cannot universally guarantee exactly-once execution.
- Blocking network operations may delay application-level deadline enforcement.
- Arbitrary unknown secrets in ordinary text cannot always be automatically detected.
- Local PostgreSQL concurrency testing does not establish hosted database networking or production-scale performance.

## Documentation

| File | Description |
|---|---|
| [README.md](README.md) | Project overview, features and setup instructions |
| [DESIGN.md](DESIGN.md) | System architecture, database design and implementation decisions |
| [EVALS.md](EVALS.md) | Evaluation results, benchmark evidence and testing |
| [DEMO.md](DEMO.md) | Demonstration recording instructions |
| [examples/README.md](examples/README.md) | Example workflow usage |
| [benchmarks/results.json](benchmarks/results.json) | Recorded AI benchmark results |