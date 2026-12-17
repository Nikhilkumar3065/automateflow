
# AutomateFlow – System Architecture and Implementation Design

**Project Name:** AutomateFlow  
**Developed By:** Nikhil Kumar  
**Company:** BusinessLabs  
**Role:** SDE 1 (AI Engineer)  
**Document Version:** 1.0  
**Document Status:** Proposed Architecture and Implementation Plan  
**Date:** 15 December 2026  

---

## 1. Problem Statement

Small businesses perform many repetitive tasks every day, such as:

- Collecting customer enquiries.
- Classifying customer messages.
- Sending notifications and emails.
- Extracting information from customer emails.
- Fetching information from external APIs.
- Storing customer and business data.
- Preparing customer reply drafts.
- Performing scheduled operations.
- Transferring information between different applications.

Performing these tasks manually consumes time, increases operational costs and introduces the possibility of human errors.

Although existing workflow automation platforms provide solutions, non-technical users may find it difficult to configure workflows, connect data between different steps and understand why an automation failed.

Another major challenge is reliability. An automation should not lose its execution progress when the application restarts, repeat the same webhook unnecessarily, expose sensitive credentials or consume unlimited AI resources.

AutomateFlow aims to solve these problems by providing an AI-assisted visual workflow automation platform with a custom, persistent and reliable Python execution engine.

---

## 2. Proposed Solution

AutomateFlow is a web-based workflow automation platform that allows users to create, configure, test, activate and monitor automated business workflows.

Users can create workflows in two ways:

1. Manually using a visual drag-and-drop workflow editor.
2. Automatically by describing their requirements in plain English to an AI copilot.

The AI copilot converts user instructions into structured workflow definitions, which are validated and displayed on the visual canvas.

Users can review, edit and test the generated workflow before activating it.

Once activated, the workflow can execute through:

- Manual triggers.
- Incoming webhook requests.
- Scheduled intervals.

A separate background worker executes workflows using AutomateFlow's custom Python execution engine.

The platform maintains detailed execution history, handles temporary failures, prevents duplicate webhook executions, preserves execution state after restarts and protects sensitive credentials.

The project will not embed or depend on an existing workflow execution engine.

---

## 3. Project Objectives

The main objectives of AutomateFlow are:

1. Enable non-technical users to automate business processes.
2. Provide a visual workflow creation interface.
3. Generate workflows from natural-language instructions.
4. Implement an independent Python workflow execution engine.
5. Support manual, webhook and scheduled triggers.
6. Support six mandatory workflow action types.
7. Allow data to pass between connected workflow steps.
8. Validate workflow structure before execution.
9. Support individual step testing.
10. Maintain immutable workflow versions.
11. Allow users to undo workflow changes.
12. Ensure only activated workflow versions can start normal executions.
13. Execute workflows independently of incoming HTTP requests.
14. Handle temporary failures through automatic retries.
15. Prevent duplicate webhook executions.
16. Recover interrupted workflows after application restarts.
17. Provide detailed and live execution history.
18. Allow users to retry failed workflow steps.
19. Encrypt credentials and protect sensitive information.
20. Control workflow execution time and AI spending.
21. Provide AI-generated workflow and failure explanations.
22. Allow users to accept or reject proposed AI fixes.
23. Deliver reproducible example workflows and evaluation results.

---

## 4. Project Scope

### 4.1 Mandatory Functional Requirements

| Module | Functionality |
|---|---|
| Authentication | User registration, login, logout and protected APIs |
| Workflow Management | Create, edit, save and manage workflows |
| Visual Editor | Add, move, configure, connect and delete workflow nodes |
| Manual Trigger | Execute an active workflow using sample input |
| Webhook Trigger | Execute an active workflow from an incoming HTTP request |
| Schedule Trigger | Execute workflows at configured intervals |
| HTTP Step | Communicate with external HTTP APIs |
| Email Step | Send emails to a local test inbox |
| Save Record Step | Store structured data in the database |
| Condition Step | Select an execution branch |
| Transform Step | Modify and restructure workflow data |
| AI Step | Classification, extraction, summarization and text generation |
| Data Picker | Select outputs from previous workflow steps |
| Step Testing | Test individual steps using sample data |
| Versioning | Preserve saved workflow definitions |
| Undo | Restore previous workflow definitions |
| Activation | Explicitly activate or deactivate workflows |
| AI Copilot | Generate, explain and propose workflow fixes |
| Background Execution | Execute workflows outside the HTTP request |
| Automatic Retry | Retry temporary execution failures |
| Idempotency | Prevent duplicate webhook executions |
| Restart Recovery | Recover interrupted execution state |
| Execution Limits | Restrict steps, attempts, time and AI usage |
| Credential Management | Securely store integration credentials |
| Run History | Display workflow and step execution details |
| Failed-Step Retry | Resume execution from a failed step |
| Saved Records | Display data generated by workflows |
| Evaluation | Five example workflows, reliability tests and AI benchmark |

### 4.2 Features Deferred Until Mandatory Requirements Are Complete

The following features are optional and will only be considered after the mandatory functionality is working and verified:

- OAuth-based integrations.
- Reusable workflow templates.
- Multiple AI model comparison.
- Controlled workflow loops.
- Advanced notification systems.
- Distributed multi-worker execution.
- Advanced analytics.

---

## 5. Selected Technology Stack

| Technology | Purpose | Reason for Selection |
|---|---|---|
| Python 3.11.3 | Backend and workflow engine | Simple syntax, strong ecosystem and suitable for AI integration |
| Django 5.2.20 | Backend framework | Built-in ORM, authentication, migrations, administration and testing |
| Django REST Framework | REST APIs | Serialization, authentication, permissions and API validation |
| django-cors-headers | Cross-origin configuration | Allows communication between approved frontend and backend origins |
| React.js | Frontend | Component-based development and interactive user interfaces |
| Vite | Frontend development and build | Fast development server and production build support |
| React Flow / @xyflow/react | Visual workflow editor | Provides draggable nodes, edges, canvas controls and connection handling |
| Axios | API communication | Simplifies frontend HTTP requests and error handling |
| React Router DOM | Navigation | Supports frontend page routing |
| Lucide React | Icons | Provides consistent interface icons |
| Neon PostgreSQL | Database | Persistent storage, JSONB, constraints, transactions and row-level locking |
| psycopg | PostgreSQL driver | Connects Python and Django to PostgreSQL |
| Google Gemini API | AI provider | Supports AI generation, classification, extraction and structured responses |
| google-genai | Gemini SDK | Provides Python integration with Gemini |
| Pydantic | Structured data validation | Validates AI-generated workflow definitions and outputs |
| Requests | HTTP integration | Executes HTTP requests with configurable methods and timeouts |
| cryptography / Fernet | Credential encryption | Provides authenticated encryption for sensitive credentials |
| python-dotenv | Environment configuration | Loads sensitive application settings from environment variables |
| Mailpit | Local email inbox | Captures test emails without contacting actual customers |
| Django Management Commands | Background worker | Runs the custom execution engine independently |
| JavaScript Polling | Live execution updates | Provides execution progress without WebSocket infrastructure |
| Django Test Framework | Automated testing | Tests application functionality, database operations and reliability |
| Git | Version control | Tracks development changes |
| GitHub | Source repository | Provides code history, submission and review access |
| Markdown | Documentation | Maintains README, DESIGN and EVALS documents |

### 5.1 AI Model Selection

AI Provider: Google Gemini.

SDK: google-genai.

The exact Gemini model will be finalized after verifying:

- Availability through the configured API key.
- Structured JSON output support.
- Response quality.
- Response speed.
- Token consumption.
- Cost.
- Reliability during workflow generation.

A fast, cost-effective Gemini model will be preferred.

The selected model's exact identifier will be recorded in README.md, DESIGN.md and EVALS.md after live testing.

### 5.2 Development Environment

- Operating System: Windows.
- IDE: Visual Studio Code.
- Python Virtual Environment: venv.
- Frontend Package Manager: npm.
- Database Hosting: Neon.
- Repository Hosting: GitHub.
- Email Testing: Local Mailpit executable.

Docker is not part of the initial architecture.

---

## 6. Complete System Architecture

AutomateFlow follows a modular monolithic architecture with a separate background execution worker.

The application is divided into the following layers:

1. Presentation Layer.
2. API and Application Layer.
3. Business Logic Layer.
4. AI Service Layer.
5. Workflow Execution Layer.
6. Data Persistence Layer.
7. External Integration Layer.
8. Security and Monitoring Layer.

### 6.1 Architecture Diagram

```mermaid
flowchart TB

    USER["Business User / Administrator"]
    WEBHOOK["External Application / Webhook"]

    subgraph FRONTEND["Presentation Layer - React + Vite"]

        AUTH_UI["Login and Registration"]
        DASHBOARD["Dashboard"]
        EDITOR["React Flow Visual Editor"]
        CONFIG["Step Configuration and Data Picker"]
        COPILOT_UI["AI Copilot Panel"]
        VERSION_UI["Version History and Activation"]
        HISTORY_UI["Live Run History"]
        CREDENTIAL_UI["Credential Management"]
        RECORD_UI["Saved Records"]

    end

    subgraph BACKEND["Django REST API and Business Logic"]

        API["REST API Gateway"]
        AUTH["Authentication and Authorization"]
        WORKFLOW["Workflow Management Service"]
        VERSION["Versioning and Activation Service"]
        TRIGGER["Manual and Webhook Trigger Service"]
        RUN_API["Run History and Retry Service"]
        CREDENTIAL["Credential Management Service"]
        RECORD["Saved Record Service"]
        COPILOT["AI Copilot Service"]
        VALIDATOR["Pydantic and Workflow Validation"]
        SECURITY["Ownership Checks and Redaction"]

    end

    subgraph DATABASE["Neon PostgreSQL Persistence Layer"]

        USERS[("Users and Auth Tokens")]
        WORKFLOWS[("Workflows and Versions")]
        CREDS[("Encrypted Credentials")]
        RUNS[("Persistent Run Queue and Checkpoints")]
        STEPS[("Step Attempts and Execution Logs")]
        EVENTS[("Webhook Events")]
        SCHEDULES[("Schedules")]
        RECORDS[("Stored Records")]

    end

    subgraph ENGINE["Custom Python Workflow Engine - Separate Process"]

        WORKER["Background Worker"]
        SCHEDULER["Interval Scheduler"]
        RECOVERY["Restart Recovery Manager"]
        EXECUTOR["DAG Execution Controller"]
        GRAPH["Dependency and Branch Manager"]
        MAPPER["Data Mapping Service"]
        RETRY["Retry and Backoff Manager"]
        LIMITS["Execution and AI Budget Manager"]
        LOGGING["Checkpoint and Safe Logging"]
        REGISTRY["Step Handler Registry"]

        subgraph HANDLERS["Independent Step Handlers"]

            HTTP_STEP["HTTP Request"]
            EMAIL_STEP["Send Email"]
            STORE_STEP["Save Record"]
            CONDITION_STEP["Condition"]
            TRANSFORM_STEP["Transform"]
            AI_STEP["AI Operation"]

        end

    end

    subgraph INTEGRATIONS["External Integrations"]

        GEMINI_ADAPTER["Server-side Gemini Adapter"]
        GEMINI["Google Gemini API"]
        EXTERNAL_API["External HTTP APIs"]
        MAILPIT["Mailpit Local SMTP and Inbox"]

    end

    USER --> AUTH_UI
    USER --> DASHBOARD
    USER --> EDITOR

    EDITOR --> CONFIG
    EDITOR --> COPILOT_UI
    EDITOR --> VERSION_UI

    AUTH_UI --> API
    DASHBOARD --> API
    EDITOR --> API
    CONFIG --> API
    COPILOT_UI --> API
    VERSION_UI --> API
    HISTORY_UI --> API
    CREDENTIAL_UI --> API
    RECORD_UI --> API

    WEBHOOK --> TRIGGER

    API --> AUTH
    API --> SECURITY
    SECURITY --> WORKFLOW
    SECURITY --> VERSION
    SECURITY --> TRIGGER
    SECURITY --> RUN_API
    SECURITY --> CREDENTIAL
    SECURITY --> RECORD
    SECURITY --> COPILOT

    AUTH --> USERS
    WORKFLOW --> VALIDATOR
    WORKFLOW --> WORKFLOWS
    VERSION --> VALIDATOR
    VERSION --> WORKFLOWS
    CREDENTIAL --> CREDS
    RECORD --> RECORDS

    COPILOT --> GEMINI_ADAPTER
    COPILOT --> VALIDATOR

    TRIGGER --> WORKFLOWS
    TRIGGER --> EVENTS
    TRIGGER --> RUNS

    RUN_API --> RUNS
    RUN_API --> STEPS

    SCHEDULER --> SCHEDULES
    SCHEDULER --> WORKFLOWS
    SCHEDULER --> RUNS

    WORKER --> RUNS
    WORKER --> RECOVERY
    WORKER --> EXECUTOR
    WORKER --> SCHEDULER

    RECOVERY --> RUNS
    RECOVERY --> STEPS

    EXECUTOR --> WORKFLOWS
    EXECUTOR --> VALIDATOR
    EXECUTOR --> GRAPH
    EXECUTOR --> MAPPER
    EXECUTOR --> RETRY
    EXECUTOR --> LIMITS
    EXECUTOR --> LOGGING
    EXECUTOR --> REGISTRY

    RETRY --> RUNS
    LIMITS --> RUNS
    LOGGING --> RUNS
    LOGGING --> STEPS

    REGISTRY --> HTTP_STEP
    REGISTRY --> EMAIL_STEP
    REGISTRY --> STORE_STEP
    REGISTRY --> CONDITION_STEP
    REGISTRY --> TRANSFORM_STEP
    REGISTRY --> AI_STEP

    HTTP_STEP --> CREDS
    HTTP_STEP --> EXTERNAL_API
    EMAIL_STEP --> MAILPIT
    STORE_STEP --> RECORDS
    AI_STEP --> GEMINI_ADAPTER
    GEMINI_ADAPTER --> GEMINI

    HISTORY_UI -. Periodic Polling .-> API
```

### 6.2 Architectural Responsibilities

| Layer | Responsibility |
|---|---|
| Presentation | Displays workflows, configurations and execution information |
| REST API | Receives frontend and external requests |
| Authentication | Identifies users and validates permissions |
| Business Logic | Handles workflow management and activation |
| Validation | Checks workflow structure, configuration and AI outputs |
| AI Service | Communicates with Gemini |
| Execution Engine | Executes workflow nodes and handles dependencies |
| Background Worker | Claims and executes queued runs |
| Scheduler | Creates scheduled workflow runs |
| Database | Maintains persistent application and execution state |
| Security | Protects credentials, ownership and sensitive information |
| Integrations | Communicates with external APIs and Mailpit |

### 6.3 Architecture Principles

- Frontend and backend responsibilities remain separate.
- Workflow execution does not take place inside frontend code.
- Complete workflow execution does not block incoming HTTP requests.
- PostgreSQL is the source of truth for execution state.
- AI-generated workflows follow the same validation as manually created workflows.
- External integrations are isolated inside step handlers.
- All normal workflow executions use a pinned, activated version.
- Security and execution limits are centrally enforced.
- AI suggestions require human approval before activation.

---

## 7. Complete Project Folder Structure

The following is the proposed final project structure.

Some files already exist. Remaining files will be created during their respective development phases.

```text
AutomateFlow/
│
├── backend/
│   │
│   ├── automateflow/
│   │   ├── __init__.py
│   │   ├── settings.py
│   │   ├── urls.py
│   │   ├── asgi.py
│   │   └── wsgi.py
│   │
│   ├── accounts/
│   │   ├── migrations/
│   │   ├── __init__.py
│   │   ├── admin.py
│   │   ├── apps.py
│   │   ├── models.py
│   │   ├── serializers.py
│   │   ├── views.py
│   │   ├── urls.py
│   │   └── tests.py
│   │
│   ├── workflows/
│   │   ├── migrations/
│   │   ├── __init__.py
│   │   ├── admin.py
│   │   ├── apps.py
│   │   ├── models.py
│   │   ├── serializers.py
│   │   ├── services.py
│   │   ├── views.py
│   │   ├── urls.py
│   │   └── tests.py
│   │
│   ├── executions/
│   │   ├── migrations/
│   │   ├── management/
│   │   │   ├── __init__.py
│   │   │   └── commands/
│   │   │       ├── __init__.py
│   │   │       └── run_worker.py
│   │   ├── __init__.py
│   │   ├── admin.py
│   │   ├── apps.py
│   │   ├── models.py
│   │   ├── serializers.py
│   │   ├── services.py
│   │   ├── views.py
│   │   ├── urls.py
│   │   └── tests.py
│   │
│   ├── credentials/
│   │   ├── migrations/
│   │   ├── __init__.py
│   │   ├── admin.py
│   │   ├── apps.py
│   │   ├── models.py
│   │   ├── serializers.py
│   │   ├── services.py
│   │   ├── views.py
│   │   ├── urls.py
│   │   └── tests.py
│   │
│   ├── copilot/
│   │   ├── migrations/
│   │   ├── __init__.py
│   │   ├── admin.py
│   │   ├── apps.py
│   │   ├── models.py
│   │   ├── ai_service.py
│   │   ├── prompts.py
│   │   ├── schemas.py
│   │   ├── serializers.py
│   │   ├── views.py
│   │   ├── urls.py
│   │   └── tests.py
│   │
│   ├── engine/
│   │   ├── __init__.py
│   │   ├── executor.py
│   │   ├── validator.py
│   │   ├── graph.py
│   │   ├── data_mapper.py
│   │   ├── retry.py
│   │   ├── recovery.py
│   │   ├── scheduler.py
│   │   ├── limits.py
│   │   ├── redactor.py
│   │   ├── exceptions.py
│   │   │
│   │   └── steps/
│   │       ├── __init__.py
│   │       ├── base.py
│   │       ├── http.py
│   │       ├── email.py
│   │       ├── storage.py
│   │       ├── condition.py
│   │       ├── transform.py
│   │       └── ai.py
│   │
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── test_retries.py
│   │   ├── test_webhooks.py
│   │   ├── test_recovery.py
│   │   ├── test_limits.py
│   │   ├── test_security.py
│   │   ├── test_branching.py
│   │   ├── test_data_mapping.py
│   │   └── test_versioning.py
│   │
│   ├── venv/
│   ├── manage.py
│   └── requirements.txt
│
├── frontend/
│   ├── public/
│   │
│   ├── src/
│   │   ├── assets/
│   │   │
│   │   ├── components/
│   │   │   ├── Sidebar.jsx
│   │   │   ├── Navbar.jsx
│   │   │   ├── Layout.jsx
│   │   │   ├── StepPalette.jsx
│   │   │   ├── StepConfig.jsx
│   │   │   ├── DataPicker.jsx
│   │   │   ├── CopilotPanel.jsx
│   │   │   ├── VersionHistory.jsx
│   │   │   ├── StepTestPanel.jsx
│   │   │   └── RunTimeline.jsx
│   │   │
│   │   ├── pages/
│   │   │   ├── Login.jsx
│   │   │   ├── Register.jsx
│   │   │   ├── Dashboard.jsx
│   │   │   ├── Workflows.jsx
│   │   │   ├── WorkflowEditor.jsx
│   │   │   ├── RunHistory.jsx
│   │   │   ├── RunDetails.jsx
│   │   │   ├── Credentials.jsx
│   │   │   └── Records.jsx
│   │   │
│   │   ├── nodes/
│   │   │   ├── TriggerNode.jsx
│   │   │   ├── ActionNode.jsx
│   │   │   └── ConditionNode.jsx
│   │   │
│   │   ├── services/
│   │   │   ├── api.js
│   │   │   ├── authService.js
│   │   │   ├── workflowService.js
│   │   │   ├── executionService.js
│   │   │   ├── credentialService.js
│   │   │   └── copilotService.js
│   │   │
│   │   ├── hooks/
│   │   │   ├── useAuth.js
│   │   │   └── useRunPolling.js
│   │   │
│   │   ├── App.jsx
│   │   ├── App.css
│   │   ├── index.css
│   │   └── main.jsx
│   │
│   ├── node_modules/
│   ├── index.html
│   ├── package.json
│   ├── package-lock.json
│   └── vite.config.js
│
├── examples/
│   ├── contact_classifier.json
│   ├── scheduled_api.json
│   ├── customer_email.json
│   ├── retry_demo.json
│   └── copilot_workflow.json
│
├── benchmarks/
│   ├── prompts.json
│   ├── run_benchmark.py
│   └── results.json
│
├── tools/
│   └── mailpit/
│       └── mailpit.exe
│
├── .env
├── .env.example
├── .gitignore
├── start.py
├── README.md
├── DESIGN.md
└── EVALS.md
```

The folder structure is a proposed blueprint. Files may be combined or reorganized during implementation if doing so improves simplicity and maintainability.

Local dependencies, executables and secret configuration files will not be committed to GitHub.

---

## 8. Backend Application Design

### 8.1 Accounts Application

Location: backend/accounts/

Responsibilities:

- Register users.
- Authenticate users.
- Issue authentication tokens.
- Revoke tokens during logout.
- Return authenticated user information.
- Protect application APIs.

Django's built-in User model will be used instead of implementing a separate custom user table.

### 8.2 Workflows Application

Location: backend/workflows/

Responsibilities:

- Create workflows.
- Update workflow metadata.
- Retrieve workflows belonging to the authenticated user.
- Save immutable workflow definitions.
- Maintain version history.
- Restore previous versions.
- Activate or deactivate workflows.
- Validate workflow ownership.

Important files:

| File | Responsibility |
|---|---|
| models.py | Workflow and WorkflowVersion database models |
| serializers.py | API input and output validation |
| services.py | Workflow creation, versioning, undo and activation |
| views.py | Workflow API operations |
| urls.py | Workflow API routes |
| tests.py | Workflow functionality tests |

### 8.3 Executions Application

Location: backend/executions/

Responsibilities:

- Create workflow execution records.
- Handle manual and webhook triggers.
- Support scheduled execution.
- Maintain the persistent run queue.
- Display run history.
- Display individual step attempts.
- Retry eligible failed workflow runs.
- Retrieve saved business records.

Important files:

| File | Responsibility |
|---|---|
| models.py | Run, step, webhook, schedule and record models |
| serializers.py | Sanitized execution API responses |
| services.py | Run creation, queueing, deduplication and retries |
| views.py | Trigger and execution APIs |
| urls.py | Execution API routes |
| run_worker.py | Background worker entry point |
| tests.py | Execution functionality tests |

### 8.4 Credentials Application

Location: backend/credentials/

Responsibilities:

- Create encrypted credentials.
- Manage credential metadata.
- Update or delete credentials.
- Validate credential ownership.
- Retrieve credentials for authorized execution handlers.
- Prevent credentials from appearing in API responses.

### 8.5 Copilot Application

Location: backend/copilot/

Responsibilities:

- Generate workflows from natural-language requirements.
- Explain existing workflows.
- Explain execution failures.
- Generate proposed workflow fixes.
- Validate AI-generated structured output.
- Apply accepted fixes as new draft versions.

Important files:

| File | Responsibility |
|---|---|
| ai_service.py | Server-side Gemini integration |
| prompts.py | AI instructions and prompt templates |
| schemas.py | Pydantic structured output schemas |
| serializers.py | Copilot request validation |
| views.py | Copilot API operations |
| urls.py | Copilot API routes |
| tests.py | AI validation and failure handling tests |

---

## 9. Custom Workflow Engine Design

Location: backend/engine/

The custom workflow engine is the central technical component of AutomateFlow.

It is responsible for determining execution order, resolving data dependencies, executing workflow steps, selecting conditional branches, handling failures and maintaining persistent execution progress.

### 9.1 Important Engine Files

| File | Responsibility |
|---|---|
| executor.py | Main workflow execution controller |
| validator.py | Workflow structure and configuration validation |
| graph.py | Graph traversal, dependencies and branch management |
| data_mapper.py | Resolve values from previous workflow outputs |
| retry.py | Retry classification and backoff calculations |
| recovery.py | Recover interrupted workflow executions |
| scheduler.py | Identify and queue due scheduled workflows |
| limits.py | Enforce time, attempt and AI usage limits |
| redactor.py | Sanitize sensitive execution information |
| exceptions.py | Define meaningful execution error types |
| steps/base.py | Common interface for workflow step handlers |
| steps/http.py | HTTP request execution |
| steps/email.py | Local email delivery |
| steps/storage.py | Persistent record creation |
| steps/condition.py | Conditional evaluation |
| steps/transform.py | Data transformation |
| steps/ai.py | AI operation execution |

The main workflow execution logic will be implemented in engine/executor.py.

### 9.2 Directed Acyclic Graph

Workflows will be represented as Directed Acyclic Graphs, also known as DAGs.

Each workflow contains:

- Nodes representing triggers or operations.
- Edges representing execution paths.
- Configuration defining the behavior of each node.
- Data references linking earlier outputs to later inputs.

A valid workflow:

```mermaid
flowchart LR
    A["Trigger"] --> B["AI Classification"]
    B --> C["Condition"]
    C -->|True| D["Send Email"]
    C -->|False| E["Save Record"]
```

A circular workflow is invalid:

```mermaid
flowchart LR
    A["Step A"] --> B["Step B"]
    B --> C["Step C"]
    C --> A
```

Circular dependencies will be rejected before activation.

### 9.3 Workflow Validation Rules

The workflow validator checks:

- Exactly one supported trigger exists.
- Node identifiers are unique.
- Node types are supported.
- Required configuration values are present.
- Edge sources and targets exist.
- All executable nodes are reachable from the trigger.
- The graph contains no cycles.
- Conditional branch configurations are valid.
- Data references point to permitted upstream outputs.
- Referenced credentials belong to the workflow owner.
- Configurations comply with execution and security limits.

Validation will occur during:

- Workflow generation.
- Workflow saving.
- Individual step testing.
- Workflow activation.
- Workflow execution.

### 9.4 Execution Algorithm

1. Receive a workflow trigger.
2. Validate trigger authorization and input.
3. Retrieve the currently activated workflow version.
4. Create a persistent WorkflowRun with queued status.
5. Return the run identifier to the caller.
6. Background worker finds an eligible queued run.
7. Atomically claim the run using a database transaction.
8. Record the worker identifier and execution lease.
9. Load the pinned workflow definition.
10. Build graph adjacency and dependency information.
11. Determine the next eligible node.
12. Resolve the node's required input values.
13. Check execution limits.
14. Create a StepRun attempt record.
15. Execute the registered step handler.
16. Validate the resulting output.
17. Persist sanitized output, branch decisions and checkpoint.
18. Continue to the next eligible node.
19. Retry temporary failures according to the retry policy.
20. Stop when a permanent failure or limit is encountered.
21. Mark unselected branch nodes as skipped.
22. Persist the final execution result.
23. Release the worker lease.

### 9.5 Conditional Branching

Condition nodes will evaluate configured values using predefined comparison operators.

Supported operators will include:

- Equals.
- Not equals.
- Greater than.
- Less than.
- Contains.
- Exists.

Arbitrary Python expressions and eval() will not be supported.

A condition returns a Boolean result and activates the matching outgoing edge.

At branch joins, the executor will wait until relevant incoming paths have been resolved. The joined node executes once when at least one selected path reaches it and its required data dependencies are satisfied.

---

## 10. Workflow Definition and JSON Schema

Workflow definitions will be stored using PostgreSQL JSONB fields.

Example:

```json
{
  "name": "Customer Contact Automation",
  "nodes": [
    {
      "id": "trigger_1",
      "type": "trigger",
      "name": "Receive Contact Form",
      "position": {
        "x": 100,
        "y": 100
      },
      "config": {
        "trigger_type": "webhook"
      }
    },
    {
      "id": "ai_1",
      "type": "ai",
      "name": "Classify Customer Message",
      "position": {
        "x": 350,
        "y": 100
      },
      "config": {
        "operation": "classify",
        "input": "{{trigger_1.message}}",
        "categories": [
          "sales",
          "support",
          "spam"
        ]
      }
    },
    {
      "id": "save_1",
      "type": "storage",
      "name": "Save Customer Record",
      "position": {
        "x": 600,
        "y": 100
      },
      "config": {
        "collection": "customer_enquiries",
        "data": {
          "email": "{{trigger_1.email}}",
          "category": "{{ai_1.category}}"
        }
      }
    }
  ],
  "edges": [
    {
      "id": "edge_1",
      "source": "trigger_1",
      "target": "ai_1"
    },
    {
      "id": "edge_2",
      "source": "ai_1",
      "target": "save_1"
    }
  ]
}
```

### 10.1 Node Properties

| Property | Purpose |
|---|---|
| id | Stable node identifier within a workflow version |
| type | Trigger or operation type |
| name | User-visible step name |
| position | Visual canvas coordinates |
| config | Operation-specific settings |

### 10.2 Edge Properties

| Property | Purpose |
|---|---|
| id | Unique edge identifier |
| source | Source node |
| target | Destination node |
| sourceHandle | Required on condition edges only. Use the string "true" or "false". |

Canvas positions are presentation metadata and do not determine execution order.

Phase 2 uses one trigger type with `config.trigger_type` set to `manual`, `webhook` or `schedule`. Manual triggers include a `sample_data` object. Schedules include an integer `interval_seconds` from 1 to 31,536,000. The editor keeps incomplete changes locally. Saving, restoring and activating use the same backend validator. The definition limit is 256 KiB. Workflow metadata stays on Workflow, while each version stores its nodes and edges.

---

## 11. Workflow Triggers

### 11.1 Manual Trigger

A manual trigger allows an authenticated user to execute an activated workflow using sample JSON data.

Implementation:

- User clicks Run Workflow.
- User provides input data.
- Frontend sends the request to Django.
- Backend validates workflow ownership and activation.
- Backend creates a queued WorkflowRun.
- Background worker executes the run.

### 11.2 Webhook Trigger

A webhook trigger allows external systems to start a workflow through an HTTP request.

Proposed endpoint:

```text
POST /api/webhooks/{webhook_token}/
```

Implementation:

- External application sends a JSON payload.
- Backend validates the scoped webhook token.
- Backend checks the event identifier.
- Duplicate events return the existing run identifier.
- New events create a WorkflowRun and WebhookEvent atomically.
- HTTP response is returned without waiting for execution.

### 11.3 Schedule Trigger

A schedule trigger runs workflows at configured intervals.

Example:

Execute a public API workflow every five minutes.

Implementation:

- Store interval configuration in the Schedule table.
- Scheduler queries enabled schedules.
- Identify schedules whose next_run_at has arrived.
- Confirm that the workflow and schedule trigger are active.
- Create a queued workflow run.
- Atomically advance next_run_at.
- Prevent duplicate scheduled executions.

The scheduler accepts the stored due occurrence once, then advances by whole intervals until the next due time is strictly in the future. This preserves the original cadence after downtime. Activation sets the first due time to one interval from activation. Deactivation disables the schedule and keeps accepted runs. Both operations and the scheduler lock the workflow before its schedule.

### 11.4 Trigger acceptance and execution history

Phase 2.6 accepts JSON objects up to 256 KiB with at most 20 levels of nesting. The manual endpoint uses the pinned sample when input_data is omitted and respects an explicit empty object. Known sensitive fields are masked before persistence. Field matching cannot identify arbitrary secrets in free text. Never use trigger payloads to transport credentials.

Webhook URLs are available only on explicit owner request. Django masks the path in request and development server logs. Any future proxy must also suppress these paths. Use a stable Idempotency-Key for each event as described in section 20.

The worker validates the pinned version and a backend acceptance marker before processing steps. Queued jobs and scheduled retries survive a worker restart. Section 21 describes interrupted running jobs.

### 11.5 Action execution and branch checkpoints

The executor keeps completed_nodes, pending_nodes, skipped_nodes and outputs. It also records active_edges, inactive_edges and condition_results. Topological order resolves every predecessor before a join. A node runs once when any incoming path is active. Otherwise it gets a skipped StepRun and all its outgoing edges become inactive. The final output is the successful terminal node's output, or an object keyed by node ID for multiple successful terminals. Storage and its checkpoint commit together.

References use dot paths, including zero-based numeric list segments such as `{{start.items.0.name}}`. A standalone reference preserves its JSON type. Embedded scalars become text. The mapper never evaluates returned strings as templates. Missing fields, skipped outputs and masked values fail explicitly. Sensitive fields are unavailable downstream. The engine does not persist a second plaintext or encrypted copy of those values. Business fields remain available separately. Credentials are decrypted only for an authorized request and kept out of node input. Credential deletion checks every saved version.

HTTP resolves and checks addresses before connecting to a checked IP. HTTPS retains the original host for certificate verification. Redirects, proxy inheritance and compressed responses are disabled. Authenticated requests require a fixed HTTPS host. Loopback is blocked by default. In addition to the isolated credential test override, a worker with AUTOMATEFLOW_RELIABILITY_DEMO=1 can reach only the four demonstration URLs on 127.0.0.1 port 8998 (/retry, /fail, /slow and /write). These four do not accept stored credentials. Response size is limited to 256 KiB. Deadlines are checked between reads. DNS and blocking socket operations can still delay interruption. SMTP accepts only local Mailpit at 127.0.0.1 port 1025.

Test Step accepts nodes, edges, node_id, optional input_data and sample_outputs. HTTP, email and AI require confirm=true. Storage previews without inserting. The unsaved test context has its own budget. DRF limits tests to 20 per minute per user, including at most three AI tests per minute, using the configured cache. The default local cache is process-specific.

Gemini 3.5 Flash-Lite uses the [Google standard text rates](https://aistudio.google.com/docs/pricing#gemini-3.5-flash-lite) of USD 0.30 per million input tokens and USD 2.50 per million output tokens including thinking. A run reserves an attempt and estimated cost before the request using prompt and schema bytes plus 2,048 tokens of margin and the configured output ceiling. Available SDK usage replaces the reservation, rounded upward to microdollars per call. Missing usage leaves a reservation, so estimates are not invoices. Other models require separate pricing. Extraction uses required nullable strings. Writing produces a draft for review.

---

## 12. Supported Workflow Action Types

### 12.1 HTTP Request Step

Purpose:

Communicate with external HTTP APIs.

Implementation:

- Python Requests library.
- Validate HTTP method and URL.
- Resolve headers, query parameters and request body.
- Retrieve authorized credentials when required.
- Apply request timeout and response-size limits.
- Parse supported response formats.
- Return structured response information.

Supported configuration:

- URL.
- HTTP method.
- Headers.
- Query parameters.
- Request body.
- Credential reference.
- Timeout within configured limits.

Illustrative output:

```json
{
  "status_code": 200,
  "body": {
    "temperature": 28
  }
}
```

Unsafe destinations, private network addresses and unrestricted redirects will be blocked, apart from explicitly configured local demonstration endpoints.

### 12.2 Send Email Step

Purpose:

Send automated notifications and demonstration emails.

Implementation:

- Django SMTP email backend.
- Local Mailpit server.
- Resolve recipient, subject and body.
- Validate test-only email recipients.
- Deliver email to the local SMTP server.
- Return delivery acceptance metadata.

Mailpit configuration:

| Setting | Value |
|---|---|
| SMTP Host | 127.0.0.1 |
| SMTP Port | 1025 |
| Web Inbox Port | 8025 |

The application will not use real customer SMTP delivery.

### 12.3 Save Record Step

Purpose:

Store information generated by workflows.

Implementation:

- Resolve configured data fields.
- Validate collection name and data size.
- Store the information in StoredRecord.
- Use run and node uniqueness to prevent duplicate records.
- Return the stored record identifier.

Example output:

```json
{
  "record_id": 15,
  "collection": "sales_leads"
}
```

### 12.4 Condition Step

Purpose:

Execute different workflow paths based on previous results.

Example configuration:

```json
{
  "left": "{{ai_1.category}}",
  "operator": "equals",
  "right": "sales"
}
```

Example output:

```json
{
  "result": true,
  "branch": "true"
}
```

### 12.5 Transform Step

Purpose:

Convert data into a required structure.

Supported operations will include:

- Selecting fields.
- Renaming fields.
- Combining values.
- Adding constant values.
- Constructing structured JSON objects.

The transform step will not execute arbitrary user-provided Python code.

### 12.6 AI Step

Purpose:

Perform language-model operations inside a workflow.

Supported operations:

- Classification.
- Extraction.
- Summarization.
- Text generation.

Implementation:

- Resolve the input data.
- Build the operation-specific prompt.
- Check AI execution limits.
- Call the server-side Gemini adapter.
- Validate the structured response.
- Update token usage and estimated cost.
- Return validated JSON output.

---

## 13. Data Mapping and Data Picker

Workflow steps need to exchange information without requiring users to write code.

AutomateFlow will support references such as:

```text
{{trigger_1.email}}
{{trigger_1.message}}
{{ai_1.category}}
{{http_1.body.temperature}}
```

The data mapping service resolves these references against outputs from previously completed steps.

A complete reference will preserve the original JSON data type where appropriate.

For example, an integer output will remain an integer rather than always being converted into a string.

### Data Picker Implementation

The frontend data picker will:

- Identify available upstream nodes.
- Display available output fields.
- Display sample values from testing where available.
- Allow users to select a field.
- Insert the corresponding internal data reference.

Users do not need to know the reference syntax.

If a field is missing, unavailable or belongs to a skipped branch, the execution engine returns a clear mapping error.

Missing values will not be silently replaced with empty strings.

---

## 14. Individual Step Testing

Users will be able to test a single workflow step before activating the workflow.

Implementation:

1. User selects a node.
2. User provides sample input or chooses previous test outputs.
3. Backend validates the node configuration.
4. Backend resolves its required data.
5. The same step handler used by the engine executes the operation.
6. The result is returned to the step-testing panel.

The test panel displays:

- Input.
- Output.
- Validation result.
- Duration.
- Error information.

Side-effecting step tests must be explicitly confirmed and isolated to safe test destinations or test records.

Testing a draft does not automatically activate the workflow.

---

## 15. AI Copilot Architecture

The AI copilot helps users build, understand and correct workflows using natural-language instructions.

### 15.1 AI Workflow Generation

Example user instruction:

"Whenever a customer submits a contact form, classify the message as sales or support and save the customer information."

Implementation:

1. Receive the user's instruction.
2. Provide the AI with the supported workflow schema.
3. Include available triggers, operations and configuration rules.
4. Request structured JSON output.
5. Parse the AI response.
6. Validate it using Pydantic.
7. Validate the generated workflow using the custom graph validator.
8. Return a reviewable workflow definition.
9. Display the generated nodes and edges on the visual canvas.
10. Allow the user to review, edit, test and save the workflow.

AI-generated workflows are drafts by default.

### 15.2 AI Workflow Explanation

The copilot receives the workflow definition and generates a plain-English explanation covering:

- What starts the workflow.
- What each node does.
- How data moves between steps.
- Which conditions are evaluated.
- Which actions may execute.
- What output the workflow produces.

The explanation operation does not modify the workflow.

### 15.3 AI Failure Explanation

When a workflow fails, the copilot receives sanitized information such as:

- Failed node type.
- Failed node configuration.
- Execution error category.
- Attempt history.
- Available upstream data.
- Relevant workflow definition.

The AI returns:

- A probable cause of failure.
- A simple explanation.
- Suggested corrective actions.

Sensitive credentials and raw secret-bearing error information are excluded.

### 15.4 AI Proposed Fix

The AI will generate a structured workflow correction or replacement definition.

The backend validates the proposed correction against the workflow version on which it was based.

The user can:

- Review the proposed changes.
- Accept the correction.
- Reject the correction.

Accepting a correction creates a new draft version.

It does not modify historical execution records or automatically activate the new version.

### 15.5 AI Configuration

| Setting | Proposed Value |
|---|---|
| Provider | Google Gemini |
| SDK | google-genai |
| Exact Model | Pending live testing |
| Temperature | 0.2 where supported |
| Output Format | Structured JSON |
| Schema Validation | Pydantic |
| Maximum Output Tokens | 2048 per call |
| Maximum AI Calls | 10 per workflow run |
| Estimated AI Budget | 0.10 USD per workflow run |

A relatively low temperature is preferred for structured workflow generation because consistency is more important than creative variation.

Invalid AI responses may receive a bounded correction attempt.

If the corrected output is still invalid, the application will return a clear error.

### 15.6 AI Output Schemas

Classification:

```json
{
  "category": "sales"
}
```

Extraction:

```json
{
  "fields": {
    "email": "customer@example.test",
    "priority": "high"
  }
}
```

Summarization:

```json
{
  "summary": "The customer is unable to access their account."
}
```

Text generation:

```json
{
  "text": "Thank you for contacting our support team."
}
```

Classification outputs must match configured categories.

Extraction outputs must match the expected field schema.

AI output is treated as untrusted data and validated before use.

### 15.7 AI Safety

The AI will not be permitted to:

- Execute arbitrary Python or shell commands.
- Bypass workflow validation.
- Automatically activate workflows.
- Access another user's credentials.
- Reveal stored secrets.
- Generate unsupported executable integrations.
- Consume unlimited API resources.

Copilot operations outside workflow runs will also receive bounded input sizes, output limits, retry limits and rate controls.

---

## 16. Database Architecture

Database: Neon PostgreSQL.

ORM: Django ORM.

The initial database design consists of:

- Eight custom application tables.
- One principal Django User table.
- Ten additional Django framework tables.

Expected total: 19 tables after the current migrations are applied to a fresh application database.

The nine principal tables contain 95 columns according to the current model definitions.

### 16.1 Principal Database Tables

| Model | Database Table | Columns |
|---|---|---:|
| User | auth_user | 11 |
| Workflow | workflows_workflow | 9 |
| WorkflowVersion | workflows_workflowversion | 8 |
| Credential | credentials_credential | 7 |
| WorkflowRun | executions_workflowrun | 26 |
| StepRun | executions_steprun | 13 |
| WebhookEvent | executions_webhookevent | 6 |
| Schedule | executions_schedule | 8 |
| StoredRecord | executions_storedrecord | 7 |

### 16.2 Entity Relationship Diagram

```mermaid
erDiagram

    USER ||--o{ WORKFLOW : owns
    USER ||--o{ CREDENTIAL : owns
    USER o|--o{ WORKFLOW_VERSION : creates

    WORKFLOW ||--o{ WORKFLOW_VERSION : contains
    WORKFLOW }o--o| WORKFLOW_VERSION : selects_active
    WORKFLOW ||--o{ WORKFLOW_RUN : executes
    WORKFLOW ||--o| SCHEDULE : configures
    WORKFLOW ||--o{ WEBHOOK_EVENT : receives
    WORKFLOW ||--o{ STORED_RECORD : produces

    WORKFLOW_VERSION ||--o{ WORKFLOW_RUN : pins_definition

    WORKFLOW_RUN ||--o{ STEP_RUN : contains
    WORKFLOW_RUN ||--o| WEBHOOK_EVENT : originates_from
    WORKFLOW_RUN ||--o{ STORED_RECORD : generates

    USER {
        int id PK
        string username UK
        string email
        string password
    }

    WORKFLOW {
        bigint id PK
        int owner_id FK
        string name
        boolean is_active
        bigint active_version_id FK
        uuid webhook_token UK
    }

    WORKFLOW_VERSION {
        bigint id PK
        bigint workflow_id FK
        int version_number
        jsonb nodes
        jsonb edges
        int created_by_id FK
    }

    CREDENTIAL {
        bigint id PK
        int owner_id FK
        string name
        string credential_type
        text encrypted_data
    }

    WORKFLOW_RUN {
        uuid id PK
        bigint workflow_id FK
        bigint version_id FK
        string status
        jsonb execution_state
        datetime lease_expires_at
        decimal estimated_cost
    }

    STEP_RUN {
        bigint id PK
        uuid run_id FK
        string node_id
        int attempt
        string status
        jsonb input_data
        jsonb output_data
    }

    WEBHOOK_EVENT {
        bigint id PK
        bigint workflow_id FK
        string event_key
        string payload_hash
        uuid run_id FK
    }

    SCHEDULE {
        bigint id PK
        bigint workflow_id FK
        int interval_seconds
        datetime next_run_at
        boolean is_enabled
    }

    STORED_RECORD {
        bigint id PK
        bigint workflow_id FK
        uuid run_id FK
        string node_id
        string collection
        jsonb data
    }
```

The active version reference is a nullable ForeignKey in the current schema. Application services must ensure that the selected version belongs to the same workflow.

### 16.3 Data Dictionary

Notation:

- PK: Primary Key.
- FK: Foreign Key.
- UQ: Unique.
- NULL: Nullable column.
- TIMESTAMPTZ: Timestamp with time zone.

Defaults described below primarily refer to Django model defaults and automatic field behavior.

---

### 16.4 User Table

Table: auth_user

Purpose: Store user authentication and identity information.

| Column | Data Type | Constraint / Purpose |
|---|---|---|
| id | INTEGER | PK |
| username | VARCHAR(150) | Unique username |
| email | VARCHAR(254) | Optional email |
| password | VARCHAR(128) | Hashed password |
| first_name | VARCHAR(150) | Optional first name |
| last_name | VARCHAR(150) | Optional last name |
| is_active | BOOLEAN | Default true |
| is_staff | BOOLEAN | Default false |
| is_superuser | BOOLEAN | Default false |
| last_login | TIMESTAMPTZ | Nullable |
| date_joined | TIMESTAMPTZ | Account creation time |

Relationships:

- One user can own multiple workflows.
- One user can own multiple credentials.
- One user can create multiple workflow versions.
- One user can have one DRF authentication token.

---

### 16.5 Workflow Table

Table: workflows_workflow

Purpose: Store workflow identity, ownership and activation information.

| Column | Data Type | Constraint / Purpose |
|---|---|---|
| id | BIGINT | PK |
| owner_id | INTEGER | FK to auth_user |
| name | VARCHAR(200) | Workflow name |
| description | TEXT | Optional description |
| is_active | BOOLEAN | Default false |
| active_version_id | BIGINT | Nullable FK to WorkflowVersion |
| webhook_token | UUID | Unique generated webhook token |
| created_at | TIMESTAMPTZ | Automatically created |
| updated_at | TIMESTAMPTZ | Automatically updated |

Relationships:

- Many workflows belong to one user.
- One workflow has multiple versions.
- One workflow has multiple runs.
- One workflow has at most one schedule.
- One workflow has multiple webhook events.
- One workflow has multiple stored records.

---

### 16.6 WorkflowVersion Table

Table: workflows_workflowversion

Purpose: Store versioned workflow definitions.

| Column | Data Type | Constraint / Purpose |
|---|---|---|
| id | BIGINT | PK |
| workflow_id | BIGINT | FK to Workflow |
| version_number | INTEGER | Minimum 1 |
| nodes | JSONB | Workflow nodes, default [] |
| edges | JSONB | Workflow connections, default [] |
| change_summary | TEXT | Description of changes |
| created_by_id | INTEGER | Nullable FK to User |
| created_at | TIMESTAMPTZ | Automatically created |

Constraints:

- Unique combination of workflow_id and version_number.
- Version number must be at least 1.

A saved workflow version will be treated as immutable by the application services.

---

### 16.7 Credential Table

Table: credentials_credential

Purpose: Store encrypted integration credentials.

| Column | Data Type | Constraint / Purpose |
|---|---|---|
| id | BIGINT | PK |
| owner_id | INTEGER | FK to User |
| name | VARCHAR(150) | Credential name |
| credential_type | VARCHAR(30) | Credential type |
| encrypted_data | TEXT | Fernet-encrypted ciphertext |
| created_at | TIMESTAMPTZ | Automatically created |
| updated_at | TIMESTAMPTZ | Automatically updated |

Supported credential types:

- api_key.
- password.
- bearer_token.
- basic_auth.
- custom.

Constraint:

Unique combination of owner_id and name.

Workflow nodes reference credential identifiers rather than storing actual secrets.

---

### 16.8 WorkflowRun Table

Table: executions_workflowrun

Purpose: Store persistent workflow execution state.

| Column | Data Type | Constraint / Purpose |
|---|---|---|
| id | UUID | PK |
| workflow_id | BIGINT | FK to Workflow |
| version_id | BIGINT | FK to WorkflowVersion |
| trigger_type | VARCHAR(20) | manual, webhook or schedule |
| status | VARCHAR(20) | Default queued |
| input_data | JSONB | Initial trigger input |
| output_data | JSONB | Final workflow output |
| execution_state | JSONB | Persistent execution checkpoint |
| current_node | VARCHAR(100) | Currently executing node |
| failed_node | VARCHAR(100) | Failed node identifier |
| error_message | TEXT | Sanitized error |
| retry_count | INTEGER | Default 0 |
| executed_steps | INTEGER | Default 0 |
| ai_calls | INTEGER | Default 0 |
| input_tokens | BIGINT | Default 0 |
| output_tokens | BIGINT | Default 0 |
| estimated_cost | NUMERIC(12,8) | Default 0 |
| worker_id | VARCHAR(100) | Worker identifier |
| lease_expires_at | TIMESTAMPTZ | Nullable worker lease expiry |
| next_attempt_at | TIMESTAMPTZ | Retry or queue readiness |
| scheduled_for | TIMESTAMPTZ | Nullable scheduled execution time |
| deadline_at | TIMESTAMPTZ | Nullable execution deadline |
| created_at | TIMESTAMPTZ | Run creation time |
| started_at | TIMESTAMPTZ | Nullable start time |
| finished_at | TIMESTAMPTZ | Nullable completion time |
| updated_at | TIMESTAMPTZ | Last state update |

Run statuses:

- queued.
- running.
- retrying.
- success.
- failed.

Indexes:

- status.
- status and next_attempt_at.
- status and lease_expires_at.

Constraint:

Unique combination of workflow_id and scheduled_for for scheduled runs with a non-null scheduled timestamp.

The WorkflowRun table is the durable source of truth for the execution queue, restart recovery and AI usage.

---

### 16.9 StepRun Table

Table: executions_steprun

Purpose: Store each individual workflow step attempt.

| Column | Data Type | Constraint / Purpose |
|---|---|---|
| id | BIGINT | PK |
| run_id | UUID | FK to WorkflowRun |
| node_id | VARCHAR(100) | Workflow node identifier |
| node_name | VARCHAR(200) | Step display name |
| node_type | VARCHAR(50) | Step type |
| status | VARCHAR(20) | Step execution status |
| attempt | INTEGER | Default 1 |
| input_data | JSONB | Sanitized step input |
| output_data | JSONB | Sanitized step output |
| error_message | TEXT | Sanitized error details |
| duration_ms | BIGINT | Execution duration |
| started_at | TIMESTAMPTZ | Start time |
| finished_at | TIMESTAMPTZ | Nullable completion time |

Step statuses:

- running.
- success.
- failed.
- interrupted.
- skipped.

Constraints:

- Unique combination of run_id, node_id and attempt.
- Attempt number must be at least 1.

Every retry creates a separate attempt record.

Previous failed attempts are preserved.

---

### 16.10 WebhookEvent Table

Table: executions_webhookevent

Purpose: Prevent duplicate webhook execution.

| Column | Data Type | Constraint / Purpose |
|---|---|---|
| id | BIGINT | PK |
| workflow_id | BIGINT | FK to Workflow |
| event_key | VARCHAR(128) | Incoming event identifier |
| payload_hash | VARCHAR(64) | SHA-256 payload hash |
| run_id | UUID | Unique FK to WorkflowRun |
| received_at | TIMESTAMPTZ | Event arrival time |

Constraints:

- Unique combination of workflow_id and event_key.
- Unique run_id.

A duplicate event will return the run already associated with the event.

---

### 16.11 Schedule Table

Table: executions_schedule

Purpose: Store interval-based workflow scheduling information.

| Column | Data Type | Constraint / Purpose |
|---|---|---|
| id | BIGINT | PK |
| workflow_id | BIGINT | Unique FK to Workflow |
| interval_seconds | INTEGER | Default 60 |
| is_enabled | BOOLEAN | Default false |
| next_run_at | TIMESTAMPTZ | Nullable and indexed |
| last_run_at | TIMESTAMPTZ | Nullable |
| created_at | TIMESTAMPTZ | Automatically created |
| updated_at | TIMESTAMPTZ | Automatically updated |

Constraints:

- One schedule per workflow.
- Interval must be greater than or equal to 1 second.

---

### 16.12 StoredRecord Table

Table: executions_storedrecord

Purpose: Store business information generated by workflows.

| Column | Data Type | Constraint / Purpose |
|---|---|---|
| id | BIGINT | PK |
| workflow_id | BIGINT | FK to Workflow |
| run_id | UUID | FK to WorkflowRun |
| node_id | VARCHAR(100) | Storage node identifier |
| collection | VARCHAR(100) | Default collection name: default |
| data | JSONB | Stored business information |
| created_at | TIMESTAMPTZ | Automatically created |

Constraint:

Unique combination of run_id and node_id.

This prevents the same storage node from creating duplicate records during retry or restart recovery.

---

### 16.13 Complete Foreign Key Mapping

| Table | Foreign Key | References | Django on_delete |
|---|---|---|---|
| Workflow | owner_id | User.id | CASCADE |
| Workflow | active_version_id | WorkflowVersion.id | SET_NULL |
| WorkflowVersion | workflow_id | Workflow.id | CASCADE |
| WorkflowVersion | created_by_id | User.id | SET_NULL |
| Credential | owner_id | User.id | CASCADE |
| WorkflowRun | workflow_id | Workflow.id | CASCADE |
| WorkflowRun | version_id | WorkflowVersion.id | RESTRICT |
| StepRun | run_id | WorkflowRun.id | CASCADE |
| WebhookEvent | workflow_id | Workflow.id | CASCADE |
| WebhookEvent | run_id | WorkflowRun.id | CASCADE |
| Schedule | workflow_id | Workflow.id | CASCADE |
| StoredRecord | workflow_id | Workflow.id | CASCADE |
| StoredRecord | run_id | WorkflowRun.id | CASCADE |

These deletion behaviors are enforced through Django ORM deletion semantics and should not be assumed to be identical SQL-level cascade actions.

### 16.14 Explicit Database Constraints

| Constraint | Purpose |
|---|---|
| unique_workflow_version | Prevent duplicate version numbers |
| workflow_version_number_positive | Enforce positive version numbers |
| unique_owner_credential_name | Prevent duplicate credential names per user |
| unique_scheduled_workflow_run | Prevent duplicate scheduled runs |
| unique_step_run_attempt | Preserve unique step attempts |
| step_run_attempt_positive | Enforce valid attempt numbers |
| unique_workflow_webhook_event | Prevent duplicate webhook events |
| schedule_interval_positive | Enforce positive scheduling intervals |
| unique_record_per_run_node | Prevent duplicate stored records |

### 16.15 Additional Django Tables

| Table | Purpose |
|---|---|
| auth_group | Store permission groups |
| auth_permission | Store model permissions |
| auth_group_permissions | Connect groups and permissions |
| auth_user_groups | Connect users and groups |
| auth_user_user_permissions | Connect users and direct permissions |
| authtoken_token | REST API authentication tokens |
| django_content_type | Identify Django models |
| django_admin_log | Track administration actions |
| django_session | Store authentication sessions |
| django_migrations | Track applied migrations |

### 16.16 Application-Level Data Integrity

Database foreign keys alone cannot enforce every workflow requirement.

The application services must verify:

- The active version belongs to its workflow.
- A run's version belongs to its workflow.
- A webhook event references a run from the same workflow.
- A stored record references a run from the same workflow.
- Credential references belong to the workflow owner.
- Referenced workflow node identifiers exist.
- Existing workflow versions are not modified.
- Deleted or unavailable credential references produce clear errors.

---

## 17. Workflow Versioning and Activation

Every saved workflow revision creates a new WorkflowVersion record.

Existing saved definitions are not overwritten.

Example:

| Version | Description | Status |
|---|---|---|
| Version 1 | Original workflow | Previous |
| Version 2 | Added AI classification | Previous |
| Version 3 | Added email notification | Active |
| Version 4 | New workflow changes | Draft |

Workflow.active_version_id identifies the selected version.

Normal manual, webhook and scheduled execution requests only start the activated version.

Individual step testing is an explicit exception intended for draft validation.

When a new version is activated, existing runs remain associated with their original pinned version.

### Undo Implementation

1. User selects a previous version.
2. Backend retrieves its immutable definition.
3. Backend creates a new version containing the selected definition.
4. The restored version remains a draft.
5. User reviews and activates the restored version if required.

Undo does not delete or overwrite historical versions.

Concurrent version creation will use transactional coordination and database uniqueness constraints.

---

## 18. Background Worker and Persistent Queue

AutomateFlow will use a custom database-backed execution queue.

The WorkflowRun table acts as the persistent queue.

Queue states:

- queued.
- running.
- retrying.
- success.
- failed.

The background worker runs independently of Django's web server.

Proposed command:

```powershell
python manage.py run_worker
```

### Worker Responsibilities

- Identify eligible queued runs.
- Identify retries whose next_attempt_at has arrived.
- Claim runs atomically.
- Maintain worker leases.
- Execute workflow nodes.
- Persist progress and results.
- Recover interrupted executions.
- Process due schedules.

PostgreSQL transactions and row-level locking will protect run claims.

Database locks will be released before external network calls so that long-running operations do not unnecessarily hold database transactions open.

The initial implementation will use one worker process to reduce operational complexity.

---

## 19. Automatic Retry Design

Automatic retries will handle temporary execution failures.

Examples of potentially retryable failures:

- Temporary network connection errors.
- HTTP 429 responses.
- Selected HTTP 5xx responses.
- Temporary Gemini service failures.

Permanent failures include:

- Invalid workflow configuration.
- Missing required data.
- Unsupported operation.
- Invalid or unavailable credentials.
- Permanent authorization errors.
- Invalid AI output after allowed correction attempts.
- Exhausted execution or AI budget.

### Retry Policy

| Attempt | Delay |
|---|---|
| Attempt 1 | Immediate |
| Attempt 2 | After approximately 2 seconds |
| Attempt 3 | After approximately 4 seconds |

MAX_STEP_ATTEMPTS includes the initial attempt. On a temporary failure the worker atomically records the failed step, schedules the same run as retrying and releases ownership. The delay is 2 raised to the failed attempt number in seconds, extended for a longer valid Retry-After. The full delay must fit within the original deadline. Polling and competing work can increase elapsed time.

HTTP GET, HEAD and OPTIONS may retry temporary transport failures and 408, 429, 500, 502, 503 or 504 responses. An explicitly configured outbound Idempotency-Key header uses a stable run and node identifier. No write destination has verified replay support. Automatic replay of HTTP writes and uncertain email submissions is blocked. Transient storage failures can retry after rollback. Temporary Gemini failures require another call and cost reservation within the persisted limits. Configuration and model output errors fail permanently.

### Retry Example

```mermaid
flowchart TD

    A["Execute HTTP Step"] --> B{"Request Successful?"}

    B -->|Yes| C["Persist Output and Continue"]

    B -->|No| D{"Retryable Failure?"}

    D -->|No| E["Mark Run Failed"]

    D -->|Yes| F{"Attempts Remaining?"}

    F -->|No| E

    F -->|Yes| G["Persist Error and Next Attempt Time"]

    G --> H["Worker Claims Retry When Due"]

    H --> A
```

Every attempt is stored separately in StepRun.

Retries involving potentially non-idempotent external actions will require particular care.

The engine will not blindly repeat an action when the previous attempt may already have succeeded.

---

## 20. Webhook Idempotency

Idempotency prevents repeated delivery of the same event from creating duplicate workflow runs.

Implementation:

1. Receive webhook payload.
2. Validate the workflow's webhook token.
3. Read a supplied event identifier or idempotency key.
4. Calculate a canonical payload hash.
5. Check existing WebhookEvent records.
6. Create the run and event in one transaction if the event is new.
7. Return the existing run if the event is a duplicate.
8. Reject conflicting requests using the same key with a different payload.

Database uniqueness:

```text
workflow_id + event_key
```

The uniqueness constraint protects against concurrent duplicate requests.

Idempotency-Key takes precedence over a top-level event_id string. Use 1–128 ASCII letters, digits, dots, underscores, colons or hyphens. Without either identifier each delivery gets a new UUID. The SHA-256 digest covers sorted, compact UTF-8 JSON before display masking. Array order matters. With a matching key and hash the endpoint returns HTTP 200 and the original run's current status, even after activation changes or deactivation. Conflicts return 409. New work requires an active webhook version and returns 202. The workflow row lock serializes acceptance. A nested savepoint rolls back the new run on an event uniqueness conflict before reading the winning row.

Webhook deduplication is scoped to a workflow rather than a specific workflow version.

---

## 21. Restart Recovery

AutomateFlow will persist workflow execution progress in PostgreSQL.

Example checkpoint:

```json
{
  "completed_nodes": [
    "trigger_1",
    "ai_1"
  ],
  "pending_nodes": [
    "condition_1"
  ],
  "skipped_nodes": [],
  "outputs": {
    "trigger_1": {
      "message": "I want to purchase a product"
    },
    "ai_1": {
      "category": "sales"
    }
  }
}
```

Checkpoint information will include:

- Completed nodes.
- Pending nodes.
- Skipped nodes.
- Selected and skipped edges.
- Persisted output values.
- Attempt information.
- AI usage counters.

### Recovery Process

```mermaid
flowchart TD

    A["Worker Starts"] --> B["Find Expired Running Leases"]

    B --> C["Identify Abandoned Runs"]

    C --> D["Mark Incomplete Attempt Interrupted"]

    D --> E["Load Persistent Execution State"]

    E --> F{"Execution Can Safely Resume?"}

    F -->|Yes| G["Resume Eligible Node"]

    F -->|No| H["Record Clear Failure or Uncertain Outcome"]

    G --> I["Continue Execution"]

    I --> J["Persist Updated Checkpoint"]
```

Each claim has a unique owner and a 60-second lease. Each step renews it, and a small heartbeat renews every 20 seconds during blocking calls until the deadline. Ownership and unexpired lease checks protect checkpoint, terminal and AI usage updates. A lost lease cannot undo an external effect.

Each worker pass examines at most 25 expired or missing leases with one transaction per run. It rechecks status and lease under lock, compares the pinned graph, acceptance marker, step history, outputs and edge decisions, and marks any running attempt interrupted. Missing ownership or inconsistent checkpoints fail closed. Safe interrupted work returns to queued with its next attempt number. Interrupted attempts count toward the per-node limit. At most MAX_STEP_ATTEMPTS recoveries may requeue a run, including crashes before an attempt starts. Stored records must match their original workflow, node, collection and payload. The worker's --once mode performs this recovery pass, checks schedules and processes at most one eligible job.

Before committing execution results, it must verify that it still owns the run.

This prevents an outdated worker from overwriting progress after a run has been reclaimed.

Execution limits and AI usage remain persisted across restarts.

### External Side-Effect Limitation

An external email or HTTP POST may succeed immediately before the application crashes.

The application may not know whether that action completed.

Exactly-once execution cannot be guaranteed for arbitrary external services without their cooperation.

The engine will:

- Use stable idempotency keys where supported.
- Use database uniqueness for internal record creation.
- Explicitly report uncertain external outcomes.
- Avoid blindly replaying potentially completed actions.

---

## 22. Retry From Failed Step

Run Details checks eligibility on the server. After confirmation, POST `/api/runs/{run_id}/retry/` locks the owner's run and checks it again. A successful request returns 202. A conflicting request returns 409 and another owner's ID returns 404.

Implementation:

1. Retrieve the failed WorkflowRun.
2. Validate ownership.
3. Confirm that the failure is eligible for retry.
4. Load the original pinned workflow version.
5. Read persisted successful outputs.
6. Requeue the run from its failed node.
7. Increment retry_count.
8. Preserve earlier StepRun attempts.
9. Continue execution using the existing checkpoint.

There is one manual cycle per run. Only a transient failure at the end of the automatic cycle qualifies. With default settings the failed step can use attempts 4 through 6. A later node keeps its ordinary three attempts. The worker creates each attempt on resumption. The API increments retry_count once and honors any remaining Retry-After delay.

The execution_state manual_retry pair records the node and previous attempt number. Replay checks compare the pinned graph, saved outputs, routing and pending order against StepRun history. Interruptions consume attempts and the run also has a recovery cap of MAX_STEP_ATTEMPTS. Uncertain HTTP writes and email submissions cannot be replayed. Older failures without evidence of a temporary failure remain ineligible.

Cumulative AI usage must not reset.

If the workflow configuration itself requires correction, the user must create and activate a new version and start a new run.

Historical execution definitions must remain unchanged.

---

## 23. Execution and AI Spending Limits

Phase 2 defaults follow. The deadline starts at first claim and survives retries and recovery. Heartbeats renew ownership only. The worker checks the deadline around actions and caps network timeouts by remaining time. DNS, multiple socket operations and blocking libraries can still delay return. A late external effect cannot be rolled back by a deadline check.

The worker reserves one call and estimated cost before Gemini. Conditional database updates check ownership, lease, previous call count and cost. The reservation uses UTF-8 prompt and schema bytes as a conservative token estimate plus 2048 for overhead and the configured output cap. [Gemini 3.5 Flash-Lite standard pricing](https://aistudio.google.com/docs/pricing#gemini-3.5-flash-lite) is USD 0.30 per million text input tokens and USD 2.50 per million output tokens including thinking. Complete reported counts replace the estimate. Partial usage can increase it. Missing usage leaves the reservation in place. Estimates are rounded up to a microdollar and do not guarantee the provider bill.

Migration `executions.0002_ai_test_budget` stores rolling reservations per owner across preview requests and processes. A locked row limits AI previews to the smaller of three and MAX_AI_CALLS in 60 seconds, subject to MAX_AI_COST. Previews keep the full reservation for that window even after failure. No extra service is required.

| Limit | Value |
|---|---:|
| Maximum workflow nodes | 30 |
| Maximum automatic attempts per step | 3 |
| Maximum automatic run duration | 300 seconds |
| Maximum HTTP timeout | 15 seconds |
| Maximum AI calls per workflow run | 10 |
| Maximum AI output tokens per call | 2048 |
| Estimated AI cost per run | 0.10 USD |
| Maximum initial worker processes | 1 |
| Circular workflows | Rejected |

### Limit Enforcement

Before executing a step, the engine checks:

- Remaining execution time.
- Existing attempt count.
- Executed-node count.
- Remaining AI call allowance.
- Remaining estimated AI spending allowance.

Before making an AI request:

- Estimate or bound input token usage.
- Reserve the AI call and estimated spending.
- Apply maximum output token limits.
- Apply a bounded request timeout.
- Count SDK retries or disable uncontrolled retries.
- Persist usage before and after the provider call.

The selected model's actual pricing assumptions must be configured before cost-based execution is enabled.

Estimated cost is not necessarily identical to the provider's actual billing.

Calls with unknown or unconfigured pricing should not bypass the spending limit.

---

## 24. Security Architecture

### 24.1 Authentication

Django's built-in authentication system will manage user accounts and password hashing.

Django REST Framework token authentication will protect application APIs.

### 24.2 Authorization

All application queries will enforce user ownership.

Users must not access another user's:

- Workflows.
- Workflow versions.
- Runs.
- Step history.
- Credentials.
- Stored records.

Webhook requests use a separate scoped token instead of an ordinary user authentication token.

### 24.3 Credential Encryption

Sensitive integration credentials will be encrypted using Fernet.

```mermaid
flowchart TD

    A["User Enters Credential"] --> B["Authenticated Credential API"]

    B --> C["Validate Ownership and Input"]

    C --> D["Encrypt Using Fernet Key"]

    D --> E[("PostgreSQL Encrypted Credential")]

    E --> F["Authorized Execution Handler"]

    F --> G["Decrypt Temporarily in Backend"]

    G --> H["Use Credential for Integration"]
```

Encryption keys are stored in environment configuration, not in the database or repository.

Credential values will be write-only through management APIs.

### 24.4 Secret Redaction

Phase 2 keeps sanitized history separate from protected trigger input. When masking changes input, Fernet protects a copy bound to the run ID inside execution_state. Only local condition comparisons can resolve the original values. Both operands are masked in history. Other mappings reject masked references. HTTP credential echoes are scrubbed at the adapter boundary and never restored. The API returns selected run fields only. Older checkpoints without encrypted input continue with their available sanitized values.

Keep FERNET_KEY and DJANGO_SECRET_KEY stable, backed up separately and outside source control. Key loss can prevent credential access or checkpoint validation. Plan re-encryption before rotation. Unknown secrets in ordinary text or transformed echoes may escape detection. Use credential references and avoid embedding secrets in workflows. External proxies must also suppress webhook paths.

Sensitive values must not appear in:

- Workflow definitions.
- Execution logs.
- Step input/output history.
- API responses.
- Error messages.
- AI prompts.
- Workflow exports.
- Django admin screens.
- GitHub repository.

The redaction service will recursively sanitize known sensitive field names and known secret values.

HTTP responses and exceptions may echo secrets, so they must be sanitized before persistence or exposure.

Decrypted credentials must not be stored in execution checkpoints.

### 24.5 HTTP Security

The HTTP handler will:

- Restrict supported protocols to HTTP and HTTPS.
- Validate destination URLs.
- Restrict private, loopback and link-local addresses.
- Block cloud metadata endpoints.
- Validate redirects or disable unrestricted redirects.
- Apply payload and response-size limits.
- Apply timeouts.
- Permit only explicitly configured local demonstration endpoints.

DNS rebinding and destination verification require particular consideration. Any remaining limitations will be documented.

### 24.6 AI Security

- External input is treated as untrusted data.
- AI output is validated before execution.
- AI cannot generate executable Python or shell commands.
- Sensitive credentials are excluded from prompts.
- User review is required before activation.

### 24.7 Email Security

All email demonstrations use the local Mailpit SMTP server.

Test recipients will use safe demonstration addresses.

The application will not be configured to relay test messages to actual customers.

### 24.8 Environment Security

Secrets will be stored in .env.

The repository will include only .env.example without real secret values.

Production usage would require HTTPS, DEBUG=False and additional deployment hardening.

---

## 25. Frontend and User Interface Design

The frontend will use a clean, professional dashboard-style interface.

The design prioritizes usability for non-technical users rather than decorative features.

### 25.1 Application Pages

| Page | Purpose |
|---|---|
| Login | Authenticate existing users |
| Register | Create user accounts |
| Dashboard | Display workflow and execution statistics |
| Workflows | List and manage workflows |
| Workflow Editor | Visually create and configure workflows |
| Run History | Display previous and current workflow runs |
| Run Details | Inspect individual step attempts and failures |
| Credentials | Manage encrypted credential references |
| Records | View data generated by workflows |

### 25.2 Dashboard Design

The dashboard will display:

- Total workflows.
- Active workflows.
- Successful runs.
- Failed runs.
- Recent workflow executions.
- Quick access to create a workflow.

Proposed layout:

```text
+------------------------------------------------------------+
| AutomateFlow                              User Account     |
+---------------+--------------------------------------------+
| Dashboard     | Dashboard                                  |
| Workflows     |                                            |
| Run History   | Total     Active     Success     Failed    |
| Credentials   | Workflows Workflows  Runs        Runs      |
| Records       |                                            |
|               | Recent Workflow Executions                 |
|               |                                            |
|               | [Create New Workflow]                      |
+---------------+--------------------------------------------+
```

### 25.3 Workflow Editor Design

The workflow editor will contain four primary areas.

1. Step palette.
2. Visual canvas.
3. Configuration and data picker panel.
4. AI copilot panel.

```text
+------------------------------------------------------------------+
| Workflow Name      Save   Versions   Undo   Activate   Run       |
+----------------+--------------------------+----------------------+
| STEP PALETTE   | VISUAL CANVAS            | CONFIGURATION        |
|                |                          |                      |
| Manual         |     [Webhook Trigger]    | Step Name            |
| Webhook        |             |            | Operation            |
| Schedule       |      [AI Classification] | Input Field          |
|                |             |            |                      |
| HTTP Request   |        [Condition]       | [Data Picker]        |
| Send Email     |         /        \       |                      |
| Save Record    |    [Email]     [Store]   | [Test Step]          |
| Condition      |                          |                      |
| Transform      |                          | Input / Output       |
| AI Step        |                          |                      |
+----------------+--------------------------+----------------------+
| AI COPILOT                                                       |
| Describe your workflow in plain English...         [Generate]   |
+------------------------------------------------------------------+
```

React Flow will provide:

- Draggable nodes.
- Connectable handles.
- Conditional branch ports.
- Zooming.
- Panning.
- Canvas controls.
- Node selection.
- Edge removal.

React Flow will not perform the actual workflow execution.

### 25.4 Run History Design

The Run History page displays:

- Workflow name.
- Run identifier.
- Workflow version.
- Trigger type.
- Execution status.
- Start time.
- Completion time.
- Duration.

The Run Details page displays:

- Individual workflow steps.
- Attempt numbers.
- Sanitized inputs and outputs.
- Errors.
- Duration.
- Skipped branches.
- Retry controls.
- AI failure explanation.
- AI proposed fix.

### 25.5 Live Execution Updates

The frontend will periodically poll the run details API.

Proposed polling interval: approximately 1–2 seconds while the run is nonterminal.

Polling stops when:

- The run succeeds.
- The run fails.
- The user navigates away.

This provides near-real-time execution visibility without requiring WebSocket infrastructure.

---

## 26. REST API Design

The following API routes are proposed and will be finalized during implementation.

### Authentication APIs

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /api/auth/register/ | Register user |
| POST | /api/auth/login/ | Authenticate user |
| POST | /api/auth/logout/ | Revoke authentication token |
| GET | /api/auth/me/ | Retrieve current user |

### Workflow APIs

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /api/workflows/ | List owned workflows |
| POST | /api/workflows/ | Create workflow |
| GET | /api/workflows/{id}/ | Retrieve workflow |
| PATCH | /api/workflows/{id}/ | Update metadata |
| GET | /api/workflows/{id}/versions/ | List versions |
| POST | /api/workflows/{id}/versions/ | Save new version |
| POST | /api/workflows/{id}/activate/ | Activate selected version |
| POST | /api/workflows/{id}/deactivate/ | Deactivate workflow |
| POST | /api/workflows/{id}/undo/ | Restore previous version |
| POST | /api/workflows/{id}/test-step/ | Test individual step |
| POST | /api/workflows/{id}/run/ | Queue manual execution |

### Execution APIs

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /api/webhooks/{token}/ | Receive webhook |
| GET | /api/workflows/{id}/webhook-url/ | Retrieve the active webhook URL without caching |
| GET | /api/workflows/{id}/schedule/ | Retrieve the owner's schedule status and occurrence times |
| GET | /api/runs/ | List owned executions |
| GET | /api/runs/{uuid}/ | Retrieve run and attempt details |
| POST | /api/runs/{uuid}/retry/ | Retry eligible failed run |
| GET | /api/records/ | List generated business records |
| GET | /api/records/{id}/ | View one owned record |

### Credential APIs

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /api/credentials/ | List credential metadata |
| GET | /api/credentials/{id}/ | Retrieve one owned credential's metadata |
| POST | /api/credentials/ | Create encrypted credential |
| PATCH | /api/credentials/{id}/ | Update credential |
| DELETE | /api/credentials/{id}/ | Delete credential |

### AI Copilot APIs

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /api/copilot/generate/ | Generate workflow |
| POST | /api/copilot/explain/ | Explain workflow |
| POST | /api/copilot/fix/ | Explain failure and propose correction |
| POST | /api/copilot/accept-fix/ | Save accepted correction as draft |

Rejected AI proposals may be discarded without modifying stored workflow definitions.

All protected endpoints will perform authentication, authorization and appropriate input validation.

---

## 27. Complete End-to-End Application Flow

Example: Customer contact classification.

1. User logs into AutomateFlow.
2. User opens the workflow editor.
3. User creates a workflow manually or using AI.
4. Workflow contains a webhook trigger.
5. AI classification node classifies incoming messages.
6. Condition nodes select sales, support or spam handling.
7. Action nodes send test emails or store records.
8. User configures data mappings.
9. User tests individual steps.
10. User saves the workflow as a new version.
11. User activates the workflow.
12. External application sends customer data.
13. Backend validates the webhook.
14. Duplicate event detection is performed.
15. A queued WorkflowRun is created.
16. HTTP response returns the run ID.
17. Background worker claims the run.
18. Engine executes the workflow nodes.
19. Gemini classifies the customer message.
20. Condition logic selects the correct branch.
21. Email or storage handler executes.
22. Step attempts and outputs are persisted.
23. Workflow reaches a terminal execution status.
24. Frontend displays the execution history.
25. User views the generated record or Mailpit email.

If a step fails temporarily, the retry manager handles the failure.

If a run is interrupted, the recovery manager loads the persisted execution checkpoint.

If the failure requires configuration changes, the AI copilot can explain the failure and propose a new draft definition.

---

## 28. Required Example Workflows

Five working workflows will be created, executed and exported.

### Example 1: Contact Form Classifier

File: examples/contact_classifier.json

Flow:

Webhook -> AI Classification -> Condition -> Email / Save Record

Purpose:

Classify customer enquiries into sales, support or spam and route them appropriately.

Expected evidence:

- Webhook execution.
- Correct classification.
- Correct branch selection.
- Local email or stored record.

### Example 2: Scheduled API Collector

File: examples/scheduled_api.json

Flow:

Schedule -> HTTP Request -> Transform -> Save Record

Purpose:

Periodically retrieve public API data and store selected fields.

Expected evidence:

- Automatic scheduled run.
- API response.
- Transformed output.
- User-visible saved record.

### Example 3: Customer Email Processor

File: examples/customer_email.json

Flow:

Manual Input -> AI Extraction -> AI Reply Draft -> Save Record

Purpose:

Extract structured information from a customer email and prepare a reply draft.

Expected evidence:

- Valid extracted fields.
- Generated reply draft.
- Stored result.

### Example 4: Retry Demonstration

File: examples/retry_demo.json

Flow:

Manual -> HTTP Request -> Save Record

A controlled test endpoint will fail twice and succeed on the third attempt.

Expected evidence:

- Attempt 1 failed.
- Attempt 2 failed.
- Attempt 3 succeeded.
- All attempts visible in run history.

### Example 5: AI Copilot-Generated Workflow

File: examples/copilot_workflow.json

Purpose:

Generate a complete workflow from one natural-language sentence.

Expected evidence:

- Original instruction.
- AI-generated workflow.
- Valid workflow definition.
- Successful execution.
- No manual workflow corrections.
- Exported JSON file.

---

## 29. Testing Strategy

Automated tests will verify engine behavior, API functionality, data integrity and security.

### 29.1 Reliability Tests

PostgreSQL concurrency tests use separate sessions and synchronize the competing threads. The queue test holds the winning transaction open until the other claimant returns, which exercises SKIP LOCKED. The stale worker test waits for ownership transfer before attempting a write. The AI test makes both callers read the same remaining allowance before reserving it.

Worker command tests use APITransactionTestCase because the command closes database connections on exit. An enclosing test transaction cannot survive that close on PostgreSQL. SQLite skips the nine PostgreSQL scenarios because it cannot verify these row locks. Run them only against a dedicated test cluster with a verified, unused test database name.

| Test | Expected Result |
|---|---|
| Temporary HTTP failure | Automatic retry succeeds |
| Permanent HTTP failure | Run stops with clear error |
| Retry exhaustion | Run fails after allowed attempts |
| Repeated webhook | One run created |
| Concurrent duplicate webhook | One committed run |
| Conflicting event payload | Request rejected |
| Duplicate schedule | Only one scheduled run |
| Worker interruption | Persistent checkpoint retained |
| Restart recovery | Completed steps preserved |
| Failed-step retry | Resume eligible failed step |
| Stale worker update | Invalid ownership update rejected |
| Duplicate storage | One record per run and storage node |

### 29.2 Workflow Validation Tests

| Test | Expected Result |
|---|---|
| Missing trigger | Rejected |
| Multiple triggers | Rejected |
| Duplicate node IDs | Rejected |
| Invalid edge | Rejected |
| Circular graph | Rejected |
| Unsupported node | Rejected |
| Unreachable node | Rejected |
| Missing configuration | Rejected |
| Missing data reference | Clear error |
| Conditional branching | Correct path executes |
| Branch join | Node executes once when eligible |
| Draft execution | Rejected for normal workflow runs |

### 29.3 Security Tests

| Test | Expected Result |
|---|---|
| Credential encryption | Database contains ciphertext |
| Credential API response | No secret value returned |
| Secret redaction | Sensitive values absent from logs |
| Cross-user workflow access | Denied |
| Cross-user credential access | Denied |
| Cross-user run access | Denied |
| Unsafe HTTP destination | Blocked |
| Secret-bearing HTTP error | Sanitized |
| Invalid webhook token | Rejected |
| Real customer email delivery | Not permitted |

### 29.4 Execution Limit Tests

- Maximum workflow size.
- Maximum retry attempts.
- Execution deadline.
- HTTP timeout.
- AI call limit.
- AI output token limit.
- AI estimated cost limit.
- Budget persistence after restart.

### 29.5 AI Tests

- Valid structured workflow generation.
- Invalid structured response rejection.
- Unsupported node rejection.
- Invalid classification rejection.
- Missing extraction field validation.
- Bounded correction attempts.
- AI provider failure handling.
- Human approval of proposed fixes.
- No automatic activation.

Automated reliability tests will use isolated test data, controlled HTTP responses and mocked AI calls where appropriate.

Live Gemini and public API tests will be reported separately.

Tests must not modify production or unrelated project databases.

---

## 30. AI Copilot Benchmark

A minimum of 15 natural-language workflow requests will be prepared.

The benchmark will include:

- Simple linear workflows.
- Conditional workflows.
- Multi-step workflows.
- Data mapping requirements.
- Scheduled workflows.
- Vague or incomplete requirements.

Suggested benchmark distribution:

| Category | Requests |
|---|---:|
| Simple workflows | 5 |
| Branching workflows | 5 |
| Vague or complex instructions | 5 |
| Total | 15 |

### Evaluation Criteria

1. Valid: Generated workflow passes schema and graph validation.
2. Runnable: Generated workflow executes in the controlled test environment.
3. Correct: Workflow produces the intended result without manual corrections.

For ambiguous instructions, correctness will be assessed against documented expected behavior and reasonable assumptions.

### Target Results

| Metric | Target |
|---|---:|
| Valid and Runnable | At least 13 out of 15 |
| Correct Without Manual Fixes | At least 11 out of 15 |

### Benchmark Files

```text
benchmarks/
├── prompts.json
├── run_benchmark.py
└── results.json
```

Results will include:

- Original instruction.
- Generated workflow definition.
- Validation status.
- Execution status.
- Run identifier.
- Correctness assessment.
- Automatic correction attempts.
- Manual corrections, if any.
- Failure reason.
- Model identifier.
- Available token and cost information.

Actual benchmark results will be recorded in EVALS.md only after performing the evaluation.

No benchmark results will be fabricated.

---

## 31. Major Architectural Decisions and Alternatives

| Selected Decision | Alternative Considered | Reason for Selection |
|---|---|---|
| Custom Python execution engine | n8n, Zapier, Make, Temporal | Existing workflow engines are prohibited by the assignment |
| DAG execution | Unrestricted graph execution | Easier dependency validation and prevents infinite cycles |
| Modular monolith | Microservices | Lower deployment complexity and easier development |
| Django | Flask, FastAPI | Integrated ORM, authentication, migrations and tests |
| Django REST Framework | Custom API handling | Consistent serialization, permissions and validation |
| React | Server-rendered templates | Better suited for an interactive visual workflow editor |
| React Flow | Custom graph canvas | Avoids unnecessary canvas rendering and interaction development |
| Neon PostgreSQL | SQLite | Better concurrent transactions and row-level locking |
| Neon | Supabase | Existing Supabase free-project limit was reached |
| Hosted PostgreSQL | Local PostgreSQL | Reduces database installation overhead |
| JSONB workflow versions | Separate Node and Edge tables | Easier snapshots, exports and version restoration |
| Separate WorkflowRun and StepRun | Single execution log object | Preserves queryable execution and attempt history |
| Database-backed queue | In-memory queue | Execution state survives process restarts |
| Custom management worker | Celery and Redis | Reduces infrastructure and keeps execution logic transparent |
| Interval scheduling | Advanced cron expressions | Meets initial scheduling requirements with lower complexity |
| Structured Gemini outputs | Free-text responses | Improves consistency and enables validation |
| Pydantic | Manual JSON checks only | Provides explicit structured data contracts |
| Human-controlled activation | Automatic AI activation | Prevents unreviewed generated workflows from executing |
| Persisted checkpoints | In-memory execution state | Supports restart recovery |
| Database uniqueness | In-memory duplicate detection | Provides persistent duplicate prevention |
| Exponential backoff | Immediate repeated retries | Reduces repeated load on temporarily failing services |
| Fernet encryption | Plain-text credential storage | Protects stored integration secrets |
| Mailpit | Gmail or production SMTP | Prevents test emails from reaching actual customers |
| Polling | WebSockets or SSE | Sufficient live visibility with simpler infrastructure |
| Python startup script | Docker Compose | Avoids container setup overhead in the initial environment |

### 31.1 Main Trade-offs

The database-backed queue is simpler to operate but may not be suitable for extremely high-volume distributed processing.

JSONB workflow definitions simplify versioning but require application-level validation of internal node and credential references.

Polling is easier to implement but introduces periodic API requests.

A single worker reduces concurrency complexity but limits simultaneous execution throughput.

Hosted PostgreSQL simplifies database setup but introduces network availability as an operational dependency.

AI structured output improves reliability but does not eliminate model errors.

The project prioritizes mandatory assignment functionality, understandability and correctness over unnecessary infrastructure complexity.

---

## 32. Development Roadmap

### Phase 1: Project Foundation and Database

1. Initialize project folders and Git.
2. Create Python virtual environment.
3. Install backend dependencies.
4. Create Django project and applications.
5. Create React frontend.
6. Configure React Flow.
7. Configure environment variables.
8. Connect Neon PostgreSQL.
9. Configure and test Mailpit.
10. Create database models.
11. Apply migrations.
12. Create test users.
13. Implement authentication APIs.
14. Configure and test Gemini.
15. Connect frontend and backend.
16. Verify foundation and commit changes.

Exit Criteria:

Working authentication, database schema, email service, AI connection and basic frontend/backend communication.

### Phase 2: Custom Workflow Engine and Reliability

1. Finalize workflow JSON schema.
2. Implement workflow validator.
3. Implement graph traversal.
4. Implement cycle detection.
5. Implement execution queue.
6. Implement background worker.
7. Implement manual trigger.
8. Implement webhook trigger.
9. Implement schedule trigger.
10. Implement six action handlers.
11. Implement data mapping.
12. Implement step testing.
13. Implement conditional branching.
14. Implement retries and backoff.
15. Implement webhook deduplication.
16. Implement restart recovery.
17. Implement failed-step retry.
18. Implement execution limits.
19. Implement centralized secret redaction.
20. Test backend execution and commit changes.

Exit Criteria:

The backend can execute valid workflows independently and pass mandatory reliability tests.

### Phase 3: Visual Editor and AI Copilot

1. Build dashboard.
2. Build workflow management page.
3. Build React Flow canvas.
4. Implement node creation and configuration.
5. Implement node connections and deletion.
6. Implement data picker.
7. Implement individual step test interface.
8. Implement workflow saving.
9. Implement version history.
10. Implement undo.
11. Implement activation controls.
12. Implement Gemini structured output service.
13. Implement AI workflow generation.
14. Implement AI workflow explanation.
15. Implement AI failure explanation.
16. Implement AI proposed fixes.
17. Implement accept and reject controls.
18. Test frontend and AI integration.
19. Commit changes.

Exit Criteria:

Users can manually create or AI-generate workflows, configure steps, save versions, activate and execute workflows through the application.

### Phase 4: Integration, Evaluation and Delivery

1. Implement run history.
2. Implement live execution updates.
3. Display detailed step attempts.
4. Implement failed-step retry interface.
5. Implement credential management interface.
6. Implement saved records interface.
7. Verify security implementation.
8. Create five example workflows.
9. Complete reliability tests.
10. Execute AI copilot benchmark.
11. Export example workflows.
12. Implement one-command startup.
13. Perform end-to-end testing.
14. Correct identified issues.
15. Update README.md.
16. Update DESIGN.md.
17. Record actual results in EVALS.md.
18. Prepare demonstration video.
19. Complete final repository commits.
20. Submit the project.

Exit Criteria:

A reviewer can reproduce the application, execute the example workflows, inspect the implementation and review actual evaluation evidence.

---

## 33. Application Startup Design

The application will use a Python startup script.

File:

```text
start.py
```

Proposed startup command:

```powershell
python start.py
```

The startup script will manage:

- Django development server.
- React frontend.
- Background execution worker.
- Interval scheduler within the worker.
- Mailpit local email server.

Architecture:

```mermaid
flowchart TD

    A["python start.py"]

    A --> B["Validate Environment"]
    B --> C["Django Backend - Port 8000"]
    B --> D["React Frontend - Port 5173"]
    B --> E["Background Worker and Scheduler"]
    B --> F["Mailpit SMTP - Port 1025"]
    F --> G["Mailpit Inbox - Port 8025"]

    C --> H[("Neon PostgreSQL")]
    E --> H
```

The script will:

- Verify required configuration.
- Check availability of required executables.
- Launch application processes.
- Report startup failures.
- Manage process shutdown.
- Avoid silently ignoring failed services.

The one-command startup assumes documented prerequisites have been installed and the environment has been configured.

---

## 34. Environment Variables

The project will maintain a .env.example file with required configuration names.

```dotenv
DJANGO_SECRET_KEY=
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

DB_ENGINE=postgresql
DB_NAME=
DB_USER=
DB_PASSWORD=
DB_HOST=
DB_PORT=5432
DB_SSLMODE=require

CORS_ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173

GEMINI_API_KEY=
GEMINI_MODEL=

FERNET_KEY=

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

Additional model pricing configuration, security allowlists and worker settings may be introduced during implementation.

No real credentials or secret values will be included in the repository.

---

## 35. Git and Repository Management

The repository will contain:

- Backend source code.
- Frontend source code.
- Django migrations.
- Python dependency definitions.
- Frontend package and lock files.
- Workflow examples.
- Benchmark scripts.
- Actual benchmark results.
- Automated tests.
- Startup script.
- Project documentation.
- Environment configuration example.

The following files will be excluded:

- .env.
- Virtual environments.
- node_modules.
- Local database files.
- Python cache files.
- Temporary logs.
- Local credential files.
- Mailpit executables.
- Generated build directories where unnecessary.

Meaningful commits will be maintained throughout development, including the required commits across both development days.

---

## 36. Assignment Requirements Traceability

| Requirement | Implementation Module |
|---|---|
| Visual workflow editor | React Flow |
| Workflow creation | workflows application |
| Manual trigger | executions application |
| Webhook trigger | executions application |
| Schedule trigger | engine/scheduler.py |
| HTTP operations | engine/steps/http.py |
| Email operations | engine/steps/email.py |
| Save records | engine/steps/storage.py |
| Conditional branching | engine/graph.py and condition.py |
| Data transformation | engine/steps/transform.py |
| AI operations | engine/steps/ai.py |
| Data picker | DataPicker.jsx and data_mapper.py |
| Step testing | StepTestPanel.jsx and backend handlers |
| Workflow versioning | WorkflowVersion model and workflow services |
| Undo | Workflow versioning service |
| Activation | Workflow.active_version |
| AI workflow generation | copilot application |
| AI explanation | copilot application |
| AI failure correction | copilot application |
| Background execution | run_worker.py |
| Automatic retries | engine/retry.py |
| Duplicate prevention | WebhookEvent and transactional services |
| Restart recovery | engine/recovery.py |
| Execution limits | engine/limits.py |
| Credential encryption | credentials application |
| Secret redaction | engine/redactor.py |
| Live run history | RunHistory.jsx and execution APIs |
| Failed-step retry | Execution services and recovery |
| Stored records | StoredRecord model |
| Example workflows | examples directory |
| AI benchmark | benchmarks directory |
| Automated tests | Backend test modules |
| One-command startup | start.py |

---

## 37. Evaluation and Scoring Priorities

| Evaluation Category | Marks |
|---|---:|
| Workflow Engine and Reliability | 30 |
| AI Copilot and AI Steps | 25 |
| Visual Editor and Run History | 15 |
| Security and Data | 10 |
| Architecture and Code Quality | 10 |
| Documentation and Demonstration | 10 |
| Total | 100 |

Engine reliability and AI functionality together account for 55 marks.

Therefore, development will prioritize:

- Correct workflow execution.
- Persistent execution state.
- Reliable failure handling.
- Structured AI output.
- Security.
- Reproducible testing.
- Clear technical explanation.

Optional features and unnecessary visual complexity will be deferred until the mandatory requirements have been completed.

---

## 38. Final Deliverables

| Deliverable | Purpose |
|---|---|
| GitHub Repository | Complete source code and commit history |
| README.md | Project overview and setup instructions |
| DESIGN.md | Final architecture and design decisions |
| EVALS.md | Actual test and benchmark results |
| examples/*.json | Five exported example workflows |
| benchmarks/prompts.json | AI evaluation instructions |
| benchmarks/run_benchmark.py | Benchmark execution script |
| benchmarks/results.json | Actual evaluation results |
| Automated Tests | Reliability, security and validation evidence |
| start.py | One-command application startup |
| .env.example | Configuration requirements |
| Demo Video | Working application demonstration |

The final README.md will follow the requested one-page format.

The final DESIGN.md will be condensed to the requested one-to-two-page format after implementation.

This detailed proposal serves as the development blueprint and architecture review document.

### Demonstration Video

The planned demonstration will cover:

1. Developer introduction with face visible during the first 30 seconds.
2. Project overview.
3. Visual workflow creation.
4. AI workflow generation from one sentence.
5. Workflow configuration and activation.
6. Live webhook execution.
7. Individual step execution history.
8. Automatic retry demonstration.
9. AI failure explanation and proposed correction.
10. Worker restart during execution and recovery.
11. Security and credential handling.
12. Example workflows and benchmark evidence.

Target video duration: 5–10 minutes.

---

## 39. Risks and Mitigation

| Risk | Mitigation |
|---|---|
| AI generates invalid workflows | Pydantic and graph validation with bounded correction |
| AI service unavailable | Controlled retry and meaningful failure messages |
| AI spending exceeds expectations | Persistent call, token and estimated cost limits |
| Duplicate webhook requests | Unique database constraints and atomic transactions |
| Worker crashes | Persistent checkpoints and worker leases |
| External action outcome uncertain | Idempotency where supported and explicit failure reporting |
| Credentials leak into logs | Centralized redaction and security tests |
| Invalid workflow relationships | Backend validation |
| Circular workflow execution | DAG cycle detection |
| Database network unavailable | Clear connection failures and persistent recovery when available |
| Limited development time | Prioritize mandatory requirements |
| Incorrect benchmark claims | Record actual outputs, executions and test evidence |
| Hosted service dependency | Document configuration, quotas and availability limitations |

---

## 40. Current Implementation Status

The following reflects the last verified development checkpoint.

| Component | Status |
|---|---|
| Project folder structure | Created |
| Local Git initialization | Completed |
| Python 3.11.3 environment | Verified |
| Django 5.2.20 installation | Verified |
| Django applications | Created |
| React frontend | Created |
| React Flow setup | Build verified |
| Environment configuration | Configured |
| Django secret key | Generated |
| Fernet encryption key | Generated |
| Neon PostgreSQL connection | Verified |
| Mailpit local server | Running |
| Django test email | Successfully received in Mailpit |
| Eight custom database models | Created and recognized |
| Migration dry run | Successful |
| Applied database migrations | Pending confirmation |
| Test users and admin access | Pending confirmation |
| Authentication APIs | Pending |
| Gemini API and exact model | Pending testing |
| Custom workflow engine | Planned |
| Background worker | Planned |
| Scheduling and triggers | Planned |
| Visual workflow editor | Planned |
| AI copilot | Planned |
| Reliability implementation | Planned |
| Security integration tests | Pending |
| Five example workflows | Pending |
| AI benchmark | Pending |
| One-command startup | Planned |
| Final evaluation results | Pending |

This section will be updated after each verified implementation milestone.

Planned functionality must not be represented as completed or tested before implementation evidence exists.

---

## 41. Expected Project Outcome

After implementation, AutomateFlow is intended to provide a complete AI-assisted workflow automation platform capable of:

- Creating visual workflows.
- Generating workflows from natural language.
- Supporting manual, webhook and scheduled execution.
- Performing HTTP, email, storage, condition, transformation and AI operations.
- Passing structured information between workflow nodes.
- Preserving workflow version history.
- Supporting human-controlled activation.
- Executing workflows in the background.
- Handling temporary failures through retries.
- Preventing duplicate webhook executions.
- Recovering interrupted workflow runs.
- Protecting sensitive credentials.
- Restricting execution time and AI consumption.
- Providing live and detailed execution visibility.
- Explaining failures and proposing AI-assisted corrections.
- Producing reproducible demonstration and evaluation evidence.

---

## 42. Conclusion

AutomateFlow is designed as an AI-assisted workflow automation platform that combines a visual workflow editor, a custom Python execution engine, persistent PostgreSQL storage and structured Gemini AI integration.

The proposed architecture emphasizes separation of responsibilities, execution reliability, data integrity, secure credential management and human-controlled automation.

The custom workflow engine is the central component of the system. It will manage workflow dependencies, data mapping, execution state, conditional branching, retries, recovery and execution limits independently of the frontend and AI provider.

The selected technology stack reduces unnecessary infrastructure complexity while supporting the mandatory assignment requirements.

The system will be evaluated through automated reliability tests, five working example workflows and a fifteen-request AI copilot benchmark.

This document represents the proposed architecture and implementation plan.

After completing the project, the architecture, folder structure, database schema, security controls, selected AI model, execution limits and evaluation results will be reviewed against the actual implementation.

Any changes, incomplete requirements or remaining limitations will be documented transparently in the final submission.

## Phase 3.1 to 3.3 visual editor

Creating a workflow saves its name and description and opens an empty canvas. The details page loads the latest immutable version, independently of the active trigger panel. React Flow 13 handles interaction. The Python validator and worker remain authoritative. A validated advanced JSON draft can return to visual editing.

The adapter stores only id, type, name, config and position for nodes and id, source, target and optional sourceHandle for connections. Missing positions receive a four-column layout in definition order. No history is rewritten. Selection, measurements, viewport and branch labels stay local. A condition owns one true and one false output, other steps have one output, and multiple paths can enter an action. A reachability check rejects loops before saving.

Configuration uses the existing credential metadata endpoint. The private webhook URL stays in the active trigger panel. Invalid JSON stays local and blocks switching nodes or saving until corrected. Navigation and reload warn on unsaved drafts. Version activation remains a separate action.

## Phase 3.4 to 3.6 data mapping, testing and history

Focus a supported configuration field to open its picker. A reverse walk finds upstream steps. If the trigger is still reachable when a source is excluded, that source may be skipped. The picker labels inferred schema paths as Expected and sanitized step-test fields as Observed. Only reference-compatible keys and numeric indexes are selectable. Masked fields and containers holding masks are excluded. The picker inserts a template with the real node ID. The Python mapper still resolves standalone values with their original types and embedded scalars as text.

The selected step uses the existing owner-scoped test-step endpoint. Other unfinished steps stay unexecuted. Synthetic samples and returned results live in React state. Successful samples can prefill downstream tests. Editing a node or changing its incoming connections clears dependent results, as does retesting or clearing a source. Moving a step preserves its samples. Storage previews differ from saved outputs, so only the runtime storage schema is offered. Mailpit, HTTP and AI tests require explicit confirmation. Existing backend restrictions, redaction, deadlines and AI budgets apply.

Version history displays a separate read-only graph while retaining the draft. Users can inspect selected configurations or return to editing. Confirmed undo creates another immutable version. Activation requires confirmation and uses a saved version ID. Saving or restoring leaves activation unchanged. The existing trigger panel and worker continue to use the version pinned at acceptance.

## Phases 3.7 to 3.12 – Copilot implementation

The editor and failed Run Details page use six authenticated POST routes under /api/copilot/. Generate accepts a prompt. Explain accepts a workflow ID and either a local definition or an owned version ID. Explain-failure and propose-fix load the owner's failed run and its pinned definition. Accept-fix and reject-fix take a proposal UUID. The server derives ownership through the workflow.

The existing Gemini Interactions client uses gemini-3.5-flash-lite with one SDK attempt, no conversation storage and a 30-second request timeout. Copilot limits prompt plus schema to 16,000 bytes, output text to 32,000 bytes and generation to the configured token cap. Pydantic checks JSON responses. Each generated node carries its type-specific configuration as encoded JSON. Django decodes it, validates the graph and checks known output names, manual sample paths and literal destinations. Generation can request one correction with validation feedback. Incomplete requests can yield a partial graph and setup questions. Applying replaces the local canvas after a dirty-state check. The existing workflow name and description remain unchanged. Saving and activating are separate decisions.

The server selects step attempts and recovery metadata without sending the private checkpoint. It masks recognized sensitive fields, configured secrets, owner credential values and webhook tokens. Unknown free-text secrets cannot reliably be recognized. External data is marked untrusted. Gemini has no execution tools. Large definitions and evidence can exceed the input limit.

CopilotCall records one reservation per provider attempt. A transaction locks the owner before checking the rolling 24-hour call and USD totals against MAX_AI_CALLS and MAX_AI_COST. This ledger is separate from runs and step previews. The existing pricing function includes thinking tokens. Failed calls or incomplete usage retain conservative estimates. Prompts and raw replies are absent from the ledger.

FixProposal stores the run, base version, original and replacement references and decision status. The only supported patch corrects a confirmed missing reference within failed Transform mapping or Save Record data using an observed path on the same source. The server resolves the resulting configuration against sanitized successful outputs and validates the full graph. The preview compares actual configurations. Acceptance locks the proposal, workflow and run, checks the latest version and failure, rebuilds the patch and calls the existing version writer in one transaction. Rejection only changes proposal status. Neither operation activates a workflow.

### Phase 3 follow-up verification, 16 December 2026

The limited repair path satisfies the tested assignment scenario. A same-source correction preserves the destination and graph while requiring observed evidence, a validated preview and explicit review. Live Chrome testing confirmed rejection, separate acceptance, replay protection, manual activation and successful storage. Both paths of a generated condition used direct trigger output. Live workflow explanation remains unconfirmed after HTTP 503. A before-and-after comparison confirmed that the failed explanation request left the selected workflow and its versions unchanged.
