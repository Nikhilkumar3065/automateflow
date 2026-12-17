# AutomateFlow — System Design and Architecture

## 1. Introduction

AutomateFlow is an AI-powered visual workflow automation platform that allows users to build, execute, monitor and manage automated workflows through a drag-and-drop interface.

The platform combines a custom Python execution engine with an AI Copilot powered by Google Gemini. Users can manually create workflows using visual nodes or generate complete workflow definitions from natural-language instructions.

The primary design objectives are:

- Provide a simple visual workflow-building experience.
- Execute workflows using a custom Python engine.
- Support reliable background execution.
- Preserve execution state across application and worker restarts.
- Prevent duplicate executions and unnecessary repeated operations.
- Provide AI-assisted workflow creation, explanation and correction.
- Protect credentials and sensitive execution data.
- Maintain human control over AI-generated changes.
- Provide transparent execution history and AI spending information.

AutomateFlow does not embed or depend on existing workflow execution engines such as n8n, Zapier, Make or Node-RED.

**GitHub Repository:** https://github.com/Nikhilkumar3065/automateflow

---

## 2. System Architecture

AutomateFlow follows a modular full-stack architecture with separate frontend, backend, execution, persistence and AI components.

### 2.1 Architecture Diagram

```text
+---------------------------------------------------+
|                       USER                        |
+-------------------------+-------------------------+
                          |
                          v
+---------------------------------------------------+
|                  REACT FRONTEND                   |
|                                                   |
| Dashboard | Visual Editor | AI Copilot            |
| Run History | Credentials | Stored Records        |
| React Flow | Axios | React Router                 |
+-------------------------+-------------------------+
                          |
                     REST APIs
                          |
                          v
+---------------------------------------------------+
|              DJANGO REST FRAMEWORK                |
|                                                   |
| Authentication | Authorization | Validation       |
| Workflow Management | Version Management          |
| Credential Management | Execution Management      |
+-----------+---------------------------+-----------+
            |                           |
            v                           v
+-----------------------+   +-----------------------+
|      POSTGRESQL       |   |      AI COPILOT        |
|                       |   |                       |
| Users                 |   | Workflow Generation   |
| Workflows             |   | Workflow Explanation  |
| Versions              |   | Failure Explanation   |
| Runs and Steps        |   | Fix Proposals         |
| Credentials           |   | Response Validation   |
| Schedules             |   | Usage Accounting      |
| Records               |   +-----------+-----------+
| AI Usage              |               |
+-----------+-----------+               v
            |                +-----------------------+
            |                |     GOOGLE GEMINI     |
            |                | gemini-3.5-flash-lite  |
            |                |   Interactions API    |
            |                +-----------+-----------+
            |                            ^
            v                            |
+---------------------------------------------------+
|           BACKGROUND WORKER AND SCHEDULER         |
|                                                   |
| Queue Claiming | Scheduled Execution               |
| Heartbeat | Retry Management | Recovery           |
+-------------------------+-------------------------+
                          |
                          v
+---------------------------------------------------+
|           CUSTOM PYTHON EXECUTION ENGINE          |
|                                                   |
| Graph Validation | Dependency Resolution          |
| Data Mapping | Branch Evaluation                  |
| Step Execution | Checkpoint Persistence           |
| Execution Limits | Security Controls              |
+-------------------------+-------------------------+
                          |
        +---------+-------+-------+---------+
        |         |       |       |         |
        v         v       v       v         v
      HTTP     Mailpit  Storage Condition Transform
      APIs      Email   Records   Logic      Data
                          |
                     AI Actions
                          |
                     Google Gemini
```

All execution progress, step outputs, retry information, AI usage and recovery checkpoints are persisted in the database.

The frontend obtains execution updates through authenticated REST APIs.

### 2.2 Architectural Components

| Component | Responsibility |
|---|---|
| React Frontend | User interface and workflow management |
| React Flow | Visual node and connection editing |
| Django | Application logic and backend services |
| Django REST Framework | API communication, validation and authentication |
| PostgreSQL | Persistent application and execution data |
| Background Worker | Asynchronous workflow processing |
| Scheduler | Automatic scheduled workflow acceptance |
| Python Execution Engine | Actual workflow execution |
| Gemini AI | AI actions and Copilot operations |
| Pydantic | Structured AI response validation |
| Fernet | Credential and protected runtime encryption |
| Mailpit | Safe local email delivery |

---

## 3. Frontend Architecture

The frontend is developed using React and Vite.

React Flow provides the visual workflow-building interface, while Axios communicates with backend APIs and React Router manages application navigation.

The frontend does not directly execute workflows or communicate with Gemini using private API credentials.

### 3.1 Application Pages

| Page | Responsibility |
|---|---|
| Login and Registration | User authentication |
| Dashboard | Workflow and execution statistics |
| Workflows | Create, view and manage workflows |
| Workflow Details | Visual editing, configuration, versioning and Copilot |
| Run History | View previous and current executions |
| Run Details | Inspect execution progress, attempts, errors and outputs |
| Credentials | Manage encrypted external API credentials |
| Records | View stored workflow data |

### 3.2 Visual Workflow Editor

The visual editor converts workflow nodes and connections into structured JSON definitions.

Implemented capabilities include:

- Drag-and-drop node creation.
- Click-to-add nodes.
- Visual input and output connections.
- Node positioning and deletion.
- Edge creation and deletion.
- Canvas zoom and navigation.
- True and false condition branches.
- Branching and joining execution paths.
- Node configuration panels.
- Visual data mapping.
- Individual node testing.
- Advanced JSON editing.
- Workflow validation.
- Persistent node positions.
- Unsaved-change protection.

Frontend graph checks prevent common invalid connections, while backend validation remains the authoritative validation mechanism.

### 3.3 Main Frontend Components

| Component | Responsibility |
|---|---|
| `App.jsx` | Application routes and authenticated layout |
| `WorkflowCanvas.jsx` | React Flow canvas, nodes and connections |
| `NodeConfigPanel.jsx` | Configuration interface for selected nodes |
| `DataPicker.jsx` | Selection of upstream output fields |
| `StepTestPanel.jsx` | Individual node execution and result display |
| `Copilot.jsx` | AI generation, explanation and repair interface |
| `graph.js` | Graph operations and workflow serialization |
| `samples.js` | Sample output handling and data reference support |
| `copilotRequest.js` | Copilot request handling |
| `WorkflowDetails.jsx` | Workflow editing, versions and activation |
| `RunDetails.jsx` | Run monitoring and AI-assisted failure analysis |

---

## 4. Backend Architecture

The backend is divided into Django applications and a separate execution engine.

This separation keeps API handling, database management, workflow execution and AI operations independent.

### 4.1 Backend Modules

| Module | Responsibility |
|---|---|
| `automateflow/` | Django project configuration and root URLs |
| `accounts/` | User registration and authentication |
| `workflows/` | Workflow definitions, validation, versions and activation |
| `executions/` | Workflow runs, step attempts and execution APIs |
| `credentials/` | Encrypted credential management |
| `copilot/` | Gemini communication, workflow generation and fix proposals |
| `engine/` | Custom workflow execution and reliability logic |
| `engine/steps/` | Individual workflow action handlers |
| `tests/` | Integration, example and concurrency verification |

### 4.2 Backend Responsibilities

The backend is responsible for:

- Authenticating API requests.
- Authorizing access to user-owned resources.
- Validating workflow definitions.
- Creating immutable workflow versions.
- Accepting workflow executions.
- Managing credentials.
- Handling webhook requests.
- Persisting execution progress.
- Processing AI Copilot requests.
- Enforcing execution and spending limits.
- Returning sanitized execution information.

The API layer does not need to wait for complete workflow execution. Accepted executions are persisted and processed independently by the background worker.

---

## 5. Database Design

PostgreSQL is the primary application database.

Neon provides the hosted PostgreSQL environment used during application development.

SQLite is supported for local development, isolated demonstrations and regression testing.

### 5.1 Entity Relationship Diagram

```text
User
 |
 +----< Workflow
 |         |
 |         +----< WorkflowVersion
 |         |          |
 |         |          +----< WorkflowRun
 |         |                     |
 |         |                     +----< StepRun
 |         |                     |
 |         |                     +----< StoredRecord
 |         |
 |         +---- Schedule
 |         |
 |         +----< WebhookEvent
 |         |
 |         +----< FixProposal
 |
 +----< Credential
 |
 +----< CopilotCall
```

The diagram represents the main logical ownership and execution relationships. Additional application constraints and relationships are defined in the Django models.

### 5.2 Database Models

| Model | Purpose | Main Stored Information |
|---|---|---|
| User | Authenticated application user | Username, authentication information |
| Workflow | Main workflow entity | Owner, name, description, activation state |
| WorkflowVersion | Immutable workflow definition | Version number, nodes, edges, change summary |
| WorkflowRun | Persistent workflow execution | Version, trigger input, status, deadline, execution progress, retry and recovery information |
| StepRun | Individual node execution attempt | Node identifier, attempt number, status, input, output, duration and error |
| Credential | External service credentials | Owner, credential metadata and encrypted secret |
| WebhookEvent | Webhook duplicate prevention | Event identifier, payload hash and associated run |
| Schedule | Scheduled workflow configuration | Interval and next scheduled execution |
| StoredRecord | Workflow-generated data | Collection name, stored data and execution association |
| CopilotCall | Copilot usage accounting | Operation, status, token usage and estimated cost |
| FixProposal | AI-generated correction | Proposed definition, related execution and approval state |

### 5.3 Database Design Principles

- Every user-owned resource is protected through ownership validation.
- Workflow versions are immutable.
- Workflow executions reference the version accepted at execution time.
- Step attempts are retained separately.
- Execution checkpoints are persistent.
- Structured workflow definitions and outputs are stored using JSON-compatible database fields.
- Sensitive credentials are encrypted before storage.
- Database transactions protect related operations.
- Uniqueness constraints prevent duplicate records and execution events.
- PostgreSQL row locking protects concurrent modifications.

### 5.4 Why PostgreSQL?

PostgreSQL was selected because the application requires:

- Persistent relational data.
- Structured JSON storage.
- Reliable database transactions.
- Concurrent worker coordination.
- Row-level locking.
- Uniqueness constraints.
- Durable execution history.
- Reliable webhook deduplication.

SQLite provides a convenient lightweight development option but is not used as evidence of PostgreSQL concurrency behavior.

---

## 6. Workflow Definition and Graph Design

Every workflow is represented as a directed graph containing nodes and edges.

A node represents a trigger or executable action.

An edge represents the execution dependency between two nodes.

### 6.1 Example Workflow Graph

```text
Webhook Trigger
       |
       v
AI Classification
       |
       v
Condition: Is Sales?
       |
  +----+----+
  |         |
 True      False
  |         |
  v         v
Email     Storage
```

A workflow definition contains information such as:

- Node identifiers.
- Node types.
- Node names.
- Node configurations.
- Visual positions.
- Source and destination connections.
- Conditional branch information.

### 6.2 Graph Validation

The backend validates workflow definitions before saving or activating them.

Validation includes:

- Supported node types.
- Unique node identifiers.
- Valid connections.
- Required trigger configuration.
- Required action configurations.
- Valid condition branches.
- Maximum node count.
- Self-connection prevention.
- Duplicate edge prevention.
- Cycle detection.
- Data-reference validation.

Topological graph validation uses Kahn's algorithm to detect circular dependencies.

Circular workflows are rejected because they could otherwise produce infinite execution loops.

The engine supports directed acyclic graphs rather than unrestricted looping workflows.

---

## 7. Workflow Triggers and Action Architecture

### 7.1 Trigger Types

AutomateFlow supports three trigger types.

| Trigger | Design |
|---|---|
| Manual | Accepts user-provided input and creates a queued execution |
| Webhook | Receives an HTTP event through a unique webhook endpoint |
| Schedule | Creates executions at configured intervals |

All triggers create persistent workflow runs that reference the applicable active workflow version.

### 7.2 Action Types

The execution engine supports six action types.

| Action | Execution Responsibility |
|---|---|
| HTTP Request | Communicate with an external HTTP API |
| Send Email | Deliver configured messages to local Mailpit |
| Save Record | Persist structured information in database collections |
| Condition | Evaluate expressions and select execution branches |
| Transform | Convert or map previous node outputs |
| AI Action | Perform Gemini-powered operations |

Each action is handled through its corresponding execution logic rather than embedding action-specific behavior throughout the graph executor.

This modular design allows the engine to manage dependencies, retries and execution state consistently across different action types.

### 7.3 AI Action Operations

The AI Action node supports:

- **Classify:** Categorizes input text.
- **Extract:** Extracts requested structured fields.
- **Summarize:** Generates concise summaries.
- **Write:** Produces text from instructions.

The Gemini response is validated against the expected response structure before the output becomes available to downstream nodes.

---

## 8. Data Mapping Architecture

Workflow nodes communicate through structured outputs.

The data mapper resolves references to outputs produced by previous nodes.

### 8.1 Reference Format

```text
{{node_id.field_name}}
```

Nested references are supported.

```text
{{node_id.customer.name}}
```

List index references are supported.

```text
{{node_id.items.0.name}}
```

An exact reference preserves the original data type, while references embedded inside text produce appropriate string representations.

### 8.2 Example

Manual Trigger output:

```json
{
  "name": "Nikhil",
  "score": 85,
  "message": "I need laptop information"
}
```

Transform configuration:

```json
{
  "customer_name": "{{start.name}}",
  "customer_score": "{{start.score}}",
  "customer_message": "{{start.message}}"
}
```

Resolved Transform output:

```json
{
  "customer_name": "Nikhil",
  "customer_score": 85,
  "customer_message": "I need laptop information"
}
```

Here, `start` represents the trigger node identifier.

### 8.3 Visual Data Picker

The data picker identifies available upstream nodes and displays their expected or observed output fields.

It supports:

- Nested objects.
- List values.
- Typed references.
- Embedded references.
- Branch-dependent availability warnings.
- Observed individual node test results.
- Expected outputs based on known schemas.

Current and downstream nodes are excluded from the available upstream data references.

If a required reference is missing or its producing node was skipped, the engine reports a controlled execution failure rather than silently producing incorrect data.

---

## 9. Custom Workflow Execution Engine

The workflow execution engine is written in Python and is independent of the visual editor.

It is responsible for determining the next executable node, resolving inputs, invoking action handlers and persisting execution state.

### 9.1 Execution Lifecycle

```text
Workflow Triggered
        |
        v
Validate Active Workflow
        |
        v
Create Queued WorkflowRun
        |
        v
Worker Claims Execution
        |
        v
Load Pinned Workflow Version
        |
        v
Identify Eligible Node
        |
        v
Resolve Node Inputs
        |
        v
Create Step Attempt
        |
        v
Execute Action Handler
        |
        v
Persist Output and Checkpoint
        |
        v
Evaluate Remaining Dependencies
        |
        +--------------------+
        |                    |
   Nodes Remaining      All Nodes Resolved
        |                    |
        v                    v
 Continue Execution       Success
```

Failures are handled through the configured retry and failure-classification mechanisms.

### 9.2 Execution Algorithm

1. Load the workflow definition associated with the accepted run.
2. Validate the execution graph and persisted state.
3. Identify nodes with resolved dependencies.
4. Resolve references using previous node outputs.
5. Create an individual step attempt.
6. Execute the appropriate action handler.
7. Validate and persist the result.
8. Save execution progress and checkpoint information.
9. Determine whether remaining nodes are executable or skipped.
10. Continue until the workflow succeeds, fails or requires a scheduled retry.

### 9.3 Conditional Branching and Joins

Condition nodes evaluate configured expressions and select the appropriate branch.

Nodes belonging exclusively to an unselected branch are marked as skipped.

For joined paths, the engine waits until incoming dependencies have been resolved before determining whether the joined node should execute.

This prevents:

- Executing incorrect branches.
- Waiting indefinitely for skipped nodes.
- Running joined nodes prematurely.
- Repeating completed nodes unnecessarily.

---

## 10. Background Worker and Scheduler

Workflow execution is separated from the main Django web server.

The application uses database-backed queue processing instead of requiring an external message broker.

### 10.1 Background Worker

The worker:

- Polls for eligible queued executions.
- Claims execution ownership transactionally.
- Loads the pinned workflow definition.
- Executes available nodes.
- Persists execution results.
- Processes scheduled retries.
- Updates ownership heartbeats.
- Recovers abandoned executions.

PostgreSQL row locking and transactional queue claiming prevent multiple workers from incorrectly executing the same run.

### 10.2 Scheduler

The scheduler tracks the next execution time of active scheduled workflows.

When a schedule becomes due, the scheduler creates an appropriate workflow run and advances the next scheduled execution time.

Database transactions and uniqueness protections prevent duplicate acceptance of the same scheduled occurrence.

Deactivating a workflow prevents new scheduled executions while preserving already accepted execution history.

### 10.3 Why Separate Background Processing?

Separating background execution from API request handling provides:

- Faster API responses.
- Independent workflow processing.
- Persistent queued work.
- Recovery after worker interruption.
- Independent handling of waiting retries.
- Better control over execution ownership.

---

## 11. Retry and Failure Management

### 11.1 Failure Classification

Execution failures are classified based on whether they are temporary, permanent or unsafe to retry.

Examples of eligible temporary failures include:

- Recoverable HTTP connection failures.
- Temporary HTTP 503 responses.
- Applicable rate-limit responses.
- Temporary AI provider failures.

Examples of permanent or non-retryable failures include:

- Invalid workflow configuration.
- Missing required data references.
- Invalid credentials.
- Exceeded execution limits.
- Unsafe external operations with uncertain completion.

### 11.2 Automatic Retry

The default policy permits three total attempts for an eligible operation.

```text
Attempt 1
    |
    v
Temporary Failure
    |
    v
Persist Retry Time: 2 Seconds
    |
    v
Attempt 2
    |
    v
Temporary Failure
    |
    v
Persist Retry Time: 4 Seconds
    |
    v
Attempt 3
    |
    +-------------+
    |             |
 Success        Failure
    |             |
 Continue     Mark Failed
```

Retry timestamps are stored in the database.

The worker does not need to remain blocked while waiting for a retry. It can process unrelated executions.

Applicable provider retry-delay information can be respected within the execution deadline.

### 11.3 Manual Retry

Users can manually retry an eligible failed execution.

Manual retry preserves the existing:

- Workflow run identifier.
- Workflow version.
- Completed nodes.
- Successful outputs.
- Previous step attempts.
- Branch decisions.
- Execution deadline.
- AI usage and spending history.

The policy permits one additional retry cycle with up to three further attempts.

Manual retry is rejected when the operation is unsafe, the execution has expired or persisted state is inconsistent.

### 11.4 External Side-Effect Safety

Read-only HTTP operations and transactionally protected internal storage operations can be retried when eligible.

Unsafe external writes and uncertain email submissions are not automatically repeated without reliable evidence that repetition is safe.

This design reduces duplicate external side effects.

---

## 12. Webhook Idempotency

Webhook events may be delivered multiple times by external systems.

AutomateFlow prevents duplicate execution when a stable event identifier is available.

### 12.1 Event Identification

The webhook handler uses:

- The `Idempotency-Key` HTTP header.
- An applicable event identifier from the request payload.
- A normalized JSON payload.
- A SHA-256 payload hash.

### 12.2 Duplicate Handling

```text
Webhook Request
       |
       v
Validate Endpoint and Workflow
       |
       v
Identify Event Key
       |
       v
Calculate Payload Hash
       |
       v
Check Existing Event
       |
       +-----------------------------+
       |              |              |
    New Event     Same Payload   Changed Payload
       |              |              |
       v              v              v
 Create Run       Return Existing   HTTP 409
 HTTP 202         Run - HTTP 200    Conflict
```

Event registration and workflow run creation are protected transactionally.

A duplicate event returns the original execution identifier instead of creating another execution.

Requests without a stable event identifier cannot be universally deduplicated.

---

## 13. Worker Restart Recovery

The execution engine persists checkpoints so that workflow progress is not lost when a worker stops unexpectedly.

### 13.1 Execution Checkpoints

Persistent execution state includes:

- Workflow run status.
- Pinned workflow version.
- Completed nodes.
- Successful outputs.
- Skipped nodes.
- Branch decisions.
- Step attempt history.
- Retry scheduling.
- Execution deadline.
- AI usage.
- Worker ownership information.

### 13.2 Worker Ownership

The worker uses:

- A persistent ownership identifier.
- A 60-second ownership lease.
- Heartbeat renewal approximately every 20 seconds.
- Ownership validation before updating execution state.

If a worker stops renewing its lease, another worker can recover the abandoned execution after the lease expires.

Stale workers are prevented from overwriting results produced by a new execution owner.

### 13.3 Recovery Flow

```text
Workflow Running
       |
       v
Worker Stops Unexpectedly
       |
       v
Ownership Lease Expires
       |
       v
New Worker Claims Run
       |
       v
Validate Saved Checkpoint
       |
       v
Mark Interrupted Attempt
       |
       v
Determine Safe Recovery
       |
       +-------------------+
       |                   |
   Safe Operation      Unsafe Operation
       |                   |
       v                   v
 Resume Execution      Mark Failed
```

Actual process interruption testing verified recovery after a successful storage step followed by an interrupted HTTP GET operation.

The completed storage step was preserved and was not duplicated.

An interrupted unsafe HTTP POST operation was not automatically replayed.

---

## 14. Workflow Version Management

Workflow versioning separates editable definitions from executable definitions.

### 14.1 Immutable Versions

Every saved workflow definition creates an immutable version.

Historical definitions are not overwritten.

Each execution references the version accepted when the execution was created.

### 14.2 Activation

Only an explicitly activated and validated version is used for new normal workflow executions.

Saving a new draft does not automatically replace the active version.

### 14.3 Undo and Restoration

Restoring an earlier version creates a new draft containing the restored definition.

Example:

```text
Version 1: Initial Workflow
Version 2: Modified Workflow
Version 3: Restored from Version 1
```

Versions 1 and 2 remain preserved.

### 14.4 Benefits

This design provides:

- Consistent execution behavior.
- Reproducible execution history.
- Safe workflow editing.
- Historical comparison.
- Controlled rollback.
- Protection against unexpected changes during active executions.

---

## 15. AI Architecture

AutomateFlow uses Google Gemini through the Gemini Interactions API.

**Model:** `gemini-3.5-flash-lite`

The same model is used for workflow AI actions and Copilot operations.

The application uses structured schemas, backend validation and persistent spending controls.

### 15.1 AI Communication Flow

```text
User Instruction or Workflow Input
                |
                v
         Django Backend
                |
                v
     Prepare Bounded AI Request
                |
                v
     Sanitize Sensitive Content
                |
                v
       Reserve AI Call Budget
                |
                v
         Gemini Interactions API
                |
                v
      Structured Response Parsing
                |
                v
        Pydantic Validation
                |
                v
 Application-Specific Validation
                |
                v
   Store Usage and Return Result
```

Provider requests are bounded by configured call, token, time and estimated spending limits.

### 15.2 AI Model Selection

The Gemini Flash-Lite model was selected because it provides a practical balance between:

- Response speed.
- Structured output support.
- Natural-language understanding.
- Classification and extraction capabilities.
- Estimated usage cost.
- Workflow-generation suitability.

The model is accessed from the backend, preventing exposure of the Gemini API key to frontend users.

### 15.3 Workflow Generation

The Copilot converts natural-language instructions into structured workflow definitions.

Generation produces information such as:

- Workflow name.
- Description.
- Nodes.
- Connections.
- Node configurations.
- Data mappings.
- Assumptions.
- Warnings.

The generated definition is passed through the normal backend workflow validator.

If the generated definition is invalid, the service permits one bounded automatic correction attempt.

Valid generated workflows are presented to the user as editable drafts.

Gemini does not directly execute generated workflows.

### 15.4 Workflow Explanation

The Copilot receives a sanitized workflow definition and generates an explanation of:

- Trigger behavior.
- Individual actions.
- Data flow.
- Conditions.
- External API operations.
- Storage behavior.
- Assumptions and warnings.

This is a read-only operation and does not create a workflow version.

### 15.5 Failure Explanation

The failure explanation service uses sanitized evidence from the failed execution.

Relevant evidence includes:

- Failed node.
- Pinned workflow version.
- Error details.
- Available input and output.
- Previous attempts.
- Execution history.

The AI identifies likely causes and suggests appropriate corrective actions.

### 15.6 AI Fix Proposals

The Copilot supports validated corrections for confirmed missing-reference failures in supported configurations.

Example:

```text
Incorrect: {{start.mesage}}
Corrected: {{start.message}}
```

The proposed workflow definition is validated before it is presented for approval.

### 15.7 Human-in-the-Loop Approval

```text
Workflow Failure
       |
       v
AI Failure Explanation
       |
       v
AI Fix Proposal
       |
       v
Validate Proposed Definition
       |
       v
Human Review
       |
  +----+----+
  |         |
Accept     Reject
  |         |
  v         v
New Draft  No Changes
  |
  v
Manual Activation
  |
  v
New Execution
```

Accepting a proposal creates a new immutable draft.

Rejecting a proposal leaves the existing workflow unchanged.

The active version is preserved until the user explicitly activates another version.

Transactional proposal handling prevents duplicate acceptance and invalid approval-state transitions.

### 15.8 AI Error Handling

The application distinguishes:

- Temporary provider unavailability.
- Rate-limit or quota errors.
- Connection failures.
- Request timeouts.
- Invalid structured responses.
- Backend workflow validation failures.

Diagnostics avoid exposing credentials, complete prompts or raw provider responses.

---

## 16. Security Architecture

Security is applied across authentication, database storage, API communication, workflow execution and AI requests.

### 16.1 Authentication and Authorization

Django and Django REST Framework provide:

- User authentication.
- Token-based API access.
- Password protection through Django authentication.
- Authenticated API permissions.
- Ownership-based resource filtering.
- Access validation for workflows, runs, records and credentials.
- Protection against unauthorized cross-user operations.

Frontend route protection improves usability, while backend authorization provides the actual security enforcement.

### 16.2 Credential Encryption

External service credentials are encrypted using Fernet before database storage.

```text
User Supplies Credential
          |
          v
Validate Ownership and Input
          |
          v
     Fernet Encryption
          |
          v
    Database Storage
          |
          v
Authorized Runtime Retrieval
          |
          v
 Temporary Decryption
          |
          v
Authorized External Request
```

Credential secrets are not returned through normal credential-listing APIs.

Workflow definitions reference credentials rather than embedding their plaintext secret values.

### 16.3 Secret Redaction

Sensitive values are redacted from API responses, execution history and applicable logs.

Protected information includes recognized:

- API keys.
- Passwords.
- Bearer tokens.
- Authorization headers.
- Cookies.
- Authentication signatures.
- Webhook tokens.
- Known encoded credential values.

Protected runtime values can be retained in encrypted checkpoint storage where required for reliable execution.

### 16.4 HTTP Request Security

The HTTP action implements protections against server-side request forgery.

Controls include:

- Destination validation.
- DNS and IP validation.
- Private-network restrictions.
- Redirect restrictions.
- Proxy restrictions.
- Request timeouts.
- Response size limits.
- Controlled credential injection.

Local reliability demonstration endpoints are accessible only through an explicit demonstration configuration.

### 16.5 AI Security

AI responses are treated as untrusted structured data.

The application:

- Validates generated workflow definitions.
- Restricts generated operations to supported nodes.
- Does not execute arbitrary AI-generated Python code.
- Sanitizes execution evidence before AI processing.
- Protects application-managed credentials.
- Applies request and spending limits.
- Requires human approval for proposed corrections.

### 16.6 Email Security

Mailpit provides a safe local SMTP environment.

Example workflow messages are delivered to the local test inbox.

AI-generated customer responses are stored as drafts where required instead of automatically contacting real customers.

### 16.7 Environment Security

Sensitive application configuration is stored in environment variables.

The `.env.example` file documents supported configuration without containing real credentials.

Actual environment files, virtual environments, generated files and local service executables are excluded from Git version control.

---

## 17. Execution Limits and Cost Management

Execution limits protect the application against uncontrolled workflows, repeated failures and excessive AI usage.

| Configuration | Default Limit |
|---|---:|
| Maximum workflow nodes | 30 |
| Maximum automatic attempts | 3 per eligible step |
| Maximum manual retry cycles | 1 |
| Additional manual retry attempts | 3 |
| Maximum workflow execution duration | 300 seconds |
| Maximum HTTP timeout | 15 seconds |
| Maximum AI calls per workflow run | 10 |
| Maximum AI output tokens per request | 2,048 |
| Estimated AI spending allowance per run | USD 0.10 |
| Worker ownership lease | 60 seconds |
| Worker heartbeat | Approximately 20 seconds |
| Maximum automatic Copilot correction attempts | 1 |

### 17.1 AI Budget Accounting

Before sending an AI request, the application reserves the estimated usage allowance.

After receiving a provider response, available token metadata is recorded and the reservation is reconciled.

Failed requests with uncertain usage retain conservative reservations.

The accounting mechanism preserves cumulative usage across:

- Automatic retries.
- Manual retries.
- Worker interruptions.
- Execution recovery.

Copilot operations and individual AI node tests also have independent persistent spending controls.

Estimated application costs are not treated as confirmed provider billing.

---

## 18. API Design

The backend provides REST APIs organized by application functionality.

### 18.1 API Groups

| API Group | Responsibility |
|---|---|
| `/api/auth/` | Registration, login, logout and current user |
| `/api/workflows/` | Workflow creation, management and validation |
| Workflow version APIs | Version creation, history, activation and restoration |
| Workflow execution APIs | Manual execution and individual node testing |
| `/api/webhooks/` | External webhook event acceptance |
| `/api/runs/` | Execution history, details and manual retry |
| `/api/credentials/` | Encrypted credential management |
| `/api/records/` | Stored record inspection and filtering |
| `/api/copilot/` | Workflow generation, explanations and fix proposals |

### 18.2 API Design Principles

- Authenticated access to private resources.
- Owner-based authorization.
- Structured request validation.
- Consistent JSON responses.
- Appropriate HTTP status codes.
- Safe error reporting.
- Sanitized execution information.
- Persistent asynchronous execution.
- Transactional handling of concurrent operations.

Workflow execution requests are accepted asynchronously rather than blocking until the entire workflow finishes.

---

## 19. Execution Monitoring and Observability

The application provides live execution monitoring through frontend polling.

Execution history contains:

- Workflow identifier and version.
- Trigger type.
- Run status.
- Execution timestamps.
- Total duration.
- Completed and skipped nodes.
- Step attempt history.
- Resolved inputs.
- Sanitized outputs.
- Individual step duration.
- Errors.
- Retry count and timing.
- Manual retry information.
- Recovery information.
- Execution deadlines.
- AI calls and tokens.
- Estimated AI spending.

### 19.1 Records Management

The Records page provides access to structured information saved by Storage nodes.

Records can be filtered by collection and associated with their originating workflow executions.

### 19.2 Individual Node Observability

Individual node testing allows users to inspect a node's behavior without executing the complete workflow.

Storage testing is preview-only.

External HTTP, email and AI operations retain applicable confirmations, execution limits and security controls.

---

## 20. Concurrency and Transaction Design

PostgreSQL transactions and row locking protect operations that can be requested concurrently.

The design includes protections for:

- Workflow version numbering.
- Background worker queue claiming.
- Duplicate webhook acceptance.
- Scheduled occurrence creation.
- Interrupted execution recovery.
- Manual retry acceptance.
- Stale-worker updates.
- AI spending reservations.
- Storage uniqueness.
- AI proposal acceptance.

Database-backed coordination allows competing worker processes to share execution state consistently.

Eleven real PostgreSQL concurrency scenarios passed using independent database connections and an isolated PostgreSQL 17.12 testing environment.

---

## 21. Example Workflow Architecture

Five complete workflow definitions demonstrate the required automation capabilities.

### 21.1 Contact Classifier

```text
Webhook
   |
   v
AI Classify
   |
   v
Condition
   |
   +------------+
   |            |
 Sales        Support
   |            |
   v            v
Mailpit       Storage
```

Demonstrates webhook handling, AI classification, conditional branching, local email delivery and database storage.

### 21.2 Scheduled Public API

```text
Schedule
   |
   v
HTTP Request
   |
   v
Transform
   |
   v
Storage
```

Demonstrates scheduled execution, external API integration, data transformation and persistent storage.

### 21.3 Customer Email Processing

```text
Customer Input
      |
      v
AI Extraction
      |
      v
AI Summarization
      |
      v
AI Reply Generation
      |
      v
Store Reply Draft
```

Demonstrates structured AI extraction, summarization, writing and safe draft storage.

### 21.4 Automatic Retry

```text
Manual Trigger
      |
      v
HTTP Request
      |
      +-- Attempt 1: HTTP 503
      +-- Attempt 2: HTTP 503
      +-- Attempt 3: HTTP 200
      |
      v
Remaining Workflow Execution
```

Demonstrates persistent retry scheduling and automatic recovery from temporary HTTP failures.

### 21.5 Entirely AI-Generated Workflow

```text
Natural-Language Instruction
            |
            v
       Gemini Copilot
            |
            v
    Generated Definition
            |
            v
         Validation
            |
            v
       Visual Canvas
            |
            v
     Save and Activate
            |
            v
   Custom Engine Execution
```

Demonstrates complete workflow generation from plain-English instructions without manual correction of the exported definition.

All five example definitions passed backend validation and live integration verification.

---

## 22. Testing Architecture

Testing is divided into backend regression, frontend regression, database concurrency, controlled integration and live AI evaluation.

### 22.1 Backend Testing

Backend tests verify:

- Authentication and authorization.
- Workflow graph validation.
- Workflow versioning.
- Data mapping.
- Action execution.
- Trigger handling.
- Automatic and manual retries.
- Webhook idempotency.
- Restart recovery.
- Execution limits.
- Credential encryption.
- Secret redaction.
- AI structured responses.
- AI spending controls.
- Fix proposal acceptance and rejection.

### 22.2 Frontend Testing

Frontend tests verify:

- Graph operations.
- Workflow serialization.
- Sample output handling.
- Data-reference support.
- Copilot request handling.

Browser integration testing verifies visual workflow editing, application navigation and backend integration.

### 22.3 Reliability Testing

A controlled local HTTP server provides predictable failure and recovery scenarios.

| Endpoint | Purpose |
|---|---|
| `/retry` | Simulates two temporary failures followed by success |
| `/fail` | Simulates persistent HTTP failure |
| `/slow` | Simulates interrupted read-only execution |
| `/write` | Tests uncertain external write completion |

The reliability tests use isolated data and explicitly enabled local test endpoints.

### 22.4 Verification Results

| Verification | Result |
|---|---|
| PostgreSQL regression | 212/212 passed |
| SQLite regression | 201 passed, 11 expected skips |
| PostgreSQL concurrency | 11/11 passed |
| Frontend regression | 9/9 passed |
| Production build | Passed |
| Frontend lint | Passed |
| Required examples | 5/5 verified |
| Worker restart recovery | Verified |
| One-command startup | Verified |

### 22.5 AI Evaluation

The Copilot benchmark uses 15 predefined natural-language prompts.

| Metric | Actual Result |
|---|---:|
| Prompts attempted | 15/15 |
| Schema-valid responses | 13/15 |
| Valid and runnable workflows | 8/15 |
| Functionally correct workflows | 7/15 |

The required runnable and functional correctness targets were not achieved.

Five vague prompts produced clarification requests rather than executable definitions.

The design prioritizes structured validation and avoids executing incomplete or unsafe generated workflows.

Detailed benchmark results, unsuccessful trials, provider errors and AI usage are documented in `EVALS.md`.

---

## 23. Application Startup Architecture

A root-level Python launcher provides one-command startup.

```powershell
python start.py
```

After the required installation, environment configuration and migrations, the launcher starts the application services.

```text
                    start.py
                       |
       +---------------+----------------+
       |               |                |
       v               v                v
 Django Server    React Frontend    Background Worker
                                         |
                                         v
                                      Scheduler

       +--------------------------------+
       |
       v
 Local Mailpit Service
```

The launcher checks required dependencies, available ports and migration status.

It prevents duplicate startup and supports clean child-process shutdown.

The startup mechanism does not silently install dependencies, expose credentials or apply database migrations against an existing configured database.

---

## 24. Main Architectural Decisions and Alternatives

### 24.1 Custom Python Engine Instead of Existing Automation Engines

**Selected approach:** Custom Python execution engine.

**Alternatives:** n8n, Zapier, Make and Node-RED.

**Reason:**

A custom engine satisfies the assignment requirement and provides direct control over dependency resolution, retries, persistent checkpoints, recovery, execution history and security restrictions.

Using an existing automation engine would hide important implementation details and would not demonstrate the required execution-engine design.

### 24.2 Django Instead of a Minimal Backend Framework

**Selected approach:** Django and Django REST Framework.

**Alternatives:** Flask and FastAPI.

**Reason:**

Django provides integrated authentication, ORM support, migrations, database transactions and application organization.

These capabilities are useful for an application containing multiple related persistent models and authenticated management APIs.

### 24.3 React Flow Instead of a Custom Canvas

**Selected approach:** React Flow.

**Alternative:** Building a visual graph editor entirely from scratch.

**Reason:**

React Flow provides reusable visual graph functionality, allowing development effort to focus on node configuration, graph validation, data mapping and backend execution.

React Flow is used only for visualization and editing, not as the workflow execution engine.

### 24.4 PostgreSQL Instead of SQLite as the Primary Database

**Selected approach:** PostgreSQL.

**Alternative:** SQLite as the primary concurrent execution database.

**Reason:**

PostgreSQL provides row locking, concurrent transaction support and stronger coordination for competing workers.

SQLite remains useful for lightweight local testing but cannot reproduce all PostgreSQL concurrency behavior.

### 24.5 Database-Backed Queue Instead of Celery and Redis

**Selected approach:** Persistent PostgreSQL-backed execution queue and custom worker.

**Alternative:** Celery with Redis or RabbitMQ.

**Reason:**

The database-backed approach keeps execution state and ownership information in one persistent system.

It reduces infrastructure complexity while providing the required queue processing, scheduling, retries and restart recovery.

An external message broker would introduce additional services and coordination requirements.

### 24.6 Persistent Checkpoints Instead of In-Memory Execution

**Selected approach:** Database-persisted execution checkpoints.

**Alternative:** Keeping workflow execution state only in Python memory.

**Reason:**

In-memory execution state is lost during process interruption.

Persistent checkpoints enable recovery, preserve successful steps and provide execution history.

### 24.7 Immutable Versions Instead of Overwriting Definitions

**Selected approach:** Immutable version history.

**Alternative:** Updating a single mutable workflow definition.

**Reason:**

Overwriting definitions could change the behavior of active executions and make historical results difficult to reproduce.

Immutable versions provide consistent execution, restoration and controlled activation.

### 24.8 Structured AI Responses Instead of Arbitrary Generated Code

**Selected approach:** Gemini structured responses validated through Pydantic and backend workflow validation.

**Alternative:** Executing arbitrary Python or JavaScript produced by an AI model.

**Reason:**

Structured workflow definitions restrict AI behavior to supported actions.

This reduces unsafe code execution risks and makes generated outputs easier to validate, inspect and evaluate.

### 24.9 Human Approval Instead of Automatic AI Repair

**Selected approach:** Validated proposals with explicit human approval.

**Alternative:** Automatically modifying and activating workflows after failures.

**Reason:**

Human approval prevents unexpected workflow changes, protects active definitions and preserves historical evidence.

### 24.10 Conservative Retry Instead of Retrying Every Operation

**Selected approach:** Failure classification and operation-aware retry.

**Alternative:** Automatically retrying every failed operation.

**Reason:**

Repeated external writes or email submissions can create duplicate side effects.

Conservative retry provides reliability without making unsupported exactly-once execution guarantees.

### 24.11 Mailpit Instead of Real Customer Email Delivery

**Selected approach:** Local Mailpit SMTP service.

**Alternative:** Sending demonstration emails through real customer email services.

**Reason:**

Mailpit enables complete email workflow testing without accidentally contacting real customers.

### 24.12 Python Launcher Instead of Mandatory Docker Infrastructure

**Selected approach:** Root-level Python startup launcher.

**Alternative:** Docker Compose-based mandatory startup.

**Reason:**

The Python launcher supports the existing Windows development environment and starts the required services after documented setup.

It avoids introducing mandatory container infrastructure for the assignment.

---

## 25. Architectural Limitations and Trade-offs

- The graph engine supports directed acyclic workflows rather than unrestricted loops.
- AI-generated workflows depend on the quality and availability of Gemini.
- Ambiguous natural-language instructions may produce clarification requests instead of executable workflows.
- Automatic AI repair is restricted to supported missing-reference corrections.
- Database polling introduces a trade-off between execution responsiveness and database activity.
- External HTTP writes and SMTP operations cannot universally guarantee exactly-once execution.
- Blocking network operations may delay application-level deadline enforcement.
- AI usage costs are estimates rather than confirmed provider billing.
- Credential redaction cannot guarantee detection of arbitrary unknown secrets embedded in unrestricted text.
- Local PostgreSQL concurrency verification does not establish production-scale performance or hosted Neon networking behavior.

These boundaries preserve correctness, security and predictable behavior without introducing unnecessary application complexity.

---

## 26. Conclusion

AutomateFlow implements a modular visual workflow automation architecture combining React, Django, PostgreSQL, a custom Python execution engine and Google Gemini.

The system provides:

- Visual workflow creation.
- Three trigger types.
- Six action types.
- Four AI operations.
- Dynamic data mapping.
- Individual node testing.
- Immutable workflow versions.
- AI-generated workflows.
- Workflow and failure explanations.
- Human-approved AI corrections.
- Persistent background execution.
- Automatic and manual retries.
- Webhook duplicate prevention.
- Worker restart recovery.
- Credential encryption.
- Secret redaction.
- Execution and AI spending limits.
- Live execution monitoring.
- One-command application startup.

The architecture separates frontend visualization, backend management, database persistence, workflow execution and AI operations.

Persistent execution state, database transactions, structured AI validation and human-controlled changes form the foundation of the application's reliability and security.

The design satisfies the core architectural requirements of the AutomateFlow assignment while providing transparent evaluation of the implemented functionality and its limitations.

---

**Author:** Nikhil Kumar

**Project:** AutomateFlow

**GitHub:** https://github.com/Nikhilkumar3065/automateflow