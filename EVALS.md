# AutomateFlow — Evaluation and Verification Report

## 1. Project Overview

AutomateFlow is an AI-powered visual workflow automation platform that allows users to create, configure, execute and manage automated workflows through a drag-and-drop interface.

The application combines a custom Python workflow execution engine with an AI Copilot powered by Google Gemini. Users can manually construct workflows or generate workflow definitions using natural-language instructions.

The system supports persistent background execution, conditional branching, data transformation, external API integration, email delivery, record storage, automatic retries, execution recovery and human-approved AI corrections.

AutomateFlow was developed without embedding existing workflow automation engines such as n8n, Zapier, Make or Node-RED.

## 2. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language and execution engine |
| Django | Backend application and business logic |
| Django REST Framework | REST APIs and authentication |
| React | Frontend interface |
| Vite | Frontend development and production build |
| React Flow (@xyflow/react) | Visual workflow canvas |
| PostgreSQL | Primary application database |
| Neon | Hosted PostgreSQL database |
| SQLite | Isolated development and regression testing |
| Google Gemini | AI actions and workflow Copilot |
| Gemini Interactions API | Structured AI communication |
| gemini-3.5-flash-lite | AI model used throughout the application |
| Pydantic | Structured AI response validation |
| Fernet | Credential and protected runtime data encryption |
| Requests | External HTTP communication |
| Mailpit | Safe local email testing |
| Git and GitHub | Version control and source code management |

## 3. Implemented Functionality

### 3.1 Authentication and User Management

- User registration, login and logout.
- Token-based API authentication.
- Protected frontend routes.
- Authenticated backend endpoints.
- User-specific workflow management.
- Ownership validation for workflows, executions, versions, records, credentials and AI fix proposals.
- Prevention of unauthorized cross-user access.
- Dashboard displaying workflow and execution statistics.

### 3.2 Visual Workflow Editor

The application provides a React Flow-based visual workflow editor.

Implemented functionality includes:

- Drag-and-drop workflow creation.
- Click-to-add node functionality.
- Node selection and repositioning.
- Visual connections between nodes.
- Input and output connection handles.
- Node and edge deletion.
- Canvas zoom, pan and fit-view controls.
- Selected-node configuration panel.
- Node configuration indicators.
- Conditional true and false connections.
- Support for branching and joining workflow paths.
- Duplicate connection prevention.
- Self-connection prevention.
- Cycle detection.
- Persistent node positions.
- Automatic positioning of older workflow definitions.
- Unsaved-change warnings.
- Advanced JSON editor for manual definition editing.
- Backend validation before saving and activation.

All visual workflows are converted into structured node and edge definitions consumed by the custom Python execution engine.

### 3.3 Workflow Triggers

| Trigger | Implementation |
|---|---|
| Manual Trigger | Starts a workflow using user-provided or configured sample input |
| Webhook Trigger | Starts a workflow when an external HTTP request reaches its unique webhook endpoint |
| Schedule Trigger | Automatically starts workflows according to a configured interval |

All three trigger types were implemented and verified.

The scheduler uses persistent database state to track scheduled executions and prevent duplicate scheduled occurrences.

### 3.4 Workflow Action Nodes

Six action node types are supported.

| Action | Functionality |
|---|---|
| HTTP Request | Communicates with external HTTP APIs |
| Send Email | Sends test emails through local Mailpit |
| Save Record | Stores structured workflow data in database collections |
| Condition | Evaluates expressions and selects true or false execution paths |
| Transform | Maps and transforms data from previous workflow outputs |
| AI Action | Performs structured AI classification, extraction, summarization and writing |

HTTP actions support request methods, URLs, headers, request bodies, credentials and configurable timeouts.

Storage actions create records that can be viewed through the application's Records page.

Condition nodes support equality, inequality, numerical comparisons, containment and empty-value checks.

### 3.5 AI Action Operations

The AI Action node supports four operations.

| Operation | Purpose |
|---|---|
| Classify | Assigns input text to one of the configured categories |
| Extract | Extracts requested structured fields from input text |
| Summarize | Produces a concise summary of supplied information |
| Write | Generates text based on user-provided instructions |

Gemini responses are validated using structured schemas and Pydantic.

The application records available token usage, execution duration and estimated AI cost.

All four AI operations were verified through automated tests and live Gemini integrations.

### 3.6 Data Mapping and Visual Data Picker

Workflow nodes can consume outputs generated by upstream nodes.

Example reference:

`{{start.message}}`

Implemented functionality:

- References to previous node outputs.
- Nested dictionary references.
- List index references.
- Typed references that preserve numerical and boolean values.
- Embedded string references.
- Visual selection of upstream output fields.
- Observed sample outputs from individual node tests.
- Expected output fields based on known schemas.
- Exclusion of current and downstream nodes.
- Branch-dependent availability warnings.
- Missing-reference error handling.
- Protection against references to unavailable or skipped outputs.
- Automatic invalidation of stale test outputs.

The visual data picker removes the requirement for users to manually understand or type complex reference paths.

### 3.7 Individual Node Testing

Users can test individual nodes directly from the visual editor.

The testing interface displays:

- Execution status.
- Resolved input.
- Sanitized output.
- Execution duration.
- Error details.
- Applicable AI token usage.
- Estimated AI spending.

HTTP, email and AI testing preserve confirmation requirements and existing safety restrictions.

Storage node testing is preview-only and does not create permanent stored records.

Individual node testing does not execute the complete workflow or modify its active version.

### 3.8 Workflow Version Management

Implemented functionality:

- Immutable workflow versions.
- Sequential version numbering.
- Version change summaries.
- Historical version inspection.
- Draft version creation.
- Undo and restoration.
- Workflow activation and deactivation.
- Separate latest and active version indicators.
- Preservation of node positions and configurations.
- Execution pinned to the accepted workflow version.

Restoring an older version creates a new draft rather than modifying historical versions.

Saving a draft does not automatically change the active workflow.

## 4. Custom Workflow Execution Engine

AutomateFlow uses a custom Python execution engine responsible for processing workflow definitions.

The engine:

- Validates workflow structure.
- Detects circular dependencies.
- Determines executable nodes.
- Resolves runtime data references.
- Executes action handlers.
- Evaluates condition branches.
- Tracks completed, skipped and failed nodes.
- Processes joins after incoming paths are resolved.
- Persists execution checkpoints.
- Records individual execution attempts.
- Enforces execution limits.
- Continues eligible interrupted executions.

The engine operates independently of the React Flow frontend.

Normal workflow execution is performed by a separate background worker using persistent database-backed execution records.

### 4.1 Execution Lifecycle

```text
Workflow Trigger
       |
       v
Create Persistent WorkflowRun
       |
       v
Background Worker Claims Run
       |
       v
Load Pinned Workflow Version
       |
       v
Execute Eligible Nodes
       |
       v
Resolve Inputs and Save Outputs
       |
       v
Persist Execution Checkpoint
       |
       v
Continue Remaining Nodes
       |
       v
Success or Failure
```

### 4.2 Execution States

The application supports the following execution states:

- Queued.
- Running.
- Retrying.
- Success.
- Failed.

Individual step attempts additionally record interrupted and skipped states.

## 5. Reliability and Recovery

### 5.1 Automatic Retry and Exponential Backoff

Temporary failures are classified separately from permanent failures.

Eligible temporary HTTP failures, provider failures and recoverable operations can be retried automatically.

The default retry policy permits three total attempts.

| Attempt | Result in Demonstration | Retry Delay |
|---|---|---|
| Attempt 1 | HTTP 503 | 2 seconds |
| Attempt 2 | HTTP 503 | 4 seconds |
| Attempt 3 | HTTP 200 | Execution continues |

Retries are persisted in the database using scheduled retry timestamps.

The worker releases ownership during backoff, allowing other workflows to execute.

Actual controlled HTTP integration testing confirmed that an endpoint failed twice and succeeded on the third attempt.

Previously successful nodes were not executed again.

Retry exhaustion testing confirmed that an unsuccessful operation stops after its configured maximum attempts.

### 5.2 Manual Retry from Failed Step

Users can manually retry eligible failed workflows using the Retry from Failed Step functionality.

Manual retry preserves:

- Original workflow run ID.
- Pinned workflow version.
- Completed nodes.
- Previous successful outputs.
- Historical step attempts.
- Branch decisions.
- Original execution deadline.
- Cumulative AI usage and spending.

One additional manual retry cycle permits up to three further attempts for an eligible failed operation.

Expired, unsafe or corrupted executions are rejected.

Actual integration testing confirmed successful manual recovery after the controlled HTTP endpoint became available.

### 5.3 Webhook Idempotency

Webhook duplicate prevention uses event identifiers, normalized JSON payloads and SHA-256 payload hashes.

The application supports the `Idempotency-Key` HTTP header and applicable event identifiers.

Verified behavior:

| Request | Expected Response |
|---|---|
| First event | HTTP 202 Accepted |
| Identical event with same key | HTTP 200 OK |
| Different payload with same key | HTTP 409 Conflict |

Actual integration testing confirmed that duplicate webhook delivery created:

- One WorkflowRun.
- One WebhookEvent.
- One StoredRecord.

Both accepted requests returned the same original run ID.

Without a header or event_id, the first accepted canonical payload starts a 60-second window for that workflow. Later matches return the original run without extending the window. An existing WebhookEvent stores the digest and receipt time. Internal keys begin with !, which explicit identifiers cannot use. Two intentional identical events cannot be distinguished from retries in this window. Give them distinct explicit identifiers.

The workflow row lock serializes concurrent PostgreSQL receipts. A duplicate returned 200 after a real worker restart. The window expiry test advanced receipt age to 61 seconds. The existing key-scope test now checks the duplicate inside the window and the separate fourth event after expiry. A five-thread file-backed SQLite check sent 24 unkeyed deliveries for six payloads alongside six manual runs. Six webhook and six manual records were stored, with 18 duplicate responses.

### 5.4 Worker Restart Recovery

The background worker uses database-backed ownership leases and heartbeat renewal.

Implemented recovery behavior:

- Detect abandoned executions.
- Detect expired worker leases.
- Validate persisted checkpoints.
- Mark interrupted attempts.
- Resume eligible unfinished operations.
- Preserve completed steps.
- Preserve workflow versions and branch decisions.
- Preserve execution deadlines and AI accounting.
- Prevent stale workers from overwriting recovered results.
- Bound recovery attempts.

Actual worker process interruption testing was performed.

Verified execution sequence:

```text
Manual Trigger       -> Success
Initial Storage      -> Success
HTTP GET Attempt 1   -> Interrupted
Worker Restart
HTTP GET Attempt 2   -> Success
Transform            -> Success
Final Storage        -> Success
```

The initial storage operation was not duplicated.

The original execution completed successfully after recovery.

### 5.5 External Side-Effect Protection

Unsafe external operations are not blindly repeated after uncertain completion.

This includes:

- HTTP POST.
- HTTP PATCH.
- HTTP PUT.
- HTTP DELETE.
- Uncertain SMTP submissions.

A controlled HTTP POST interruption test confirmed that the external endpoint received only one request and automatic replay was blocked.

Storage operations use database uniqueness constraints and transactional checkpoint handling to prevent duplicate records.

### 5.6 Continuous Worker Operation

A continuous-worker functional test verified:

- Processing queued workflows.
- Persistent automatic retries.
- Unrelated execution during another workflow's backoff.
- Scheduled workflow acceptance.
- Recovery after permanent workflow failures.
- Clean worker shutdown.

The recorded continuous-worker test processed eight logical workflow runs and twelve worker claims, including four successful scheduled runs.

## 6. AI Copilot

The AI Copilot uses `gemini-3.5-flash-lite` through the Gemini Interactions API.

### 6.1 Workflow Generation

Users describe a workflow using natural-language instructions.

The Copilot generates:

- Workflow name and description.
- Trigger nodes.
- Action nodes.
- Node configurations.
- Connections.
- Data references.
- Assumptions.
- Warnings.
- Workflow explanations.

Generated definitions are validated by the existing backend workflow validator.

Invalid generated definitions can receive one bounded automatic correction attempt.

AI-generated workflows remain editable drafts until explicitly saved and activated by the user.

Actual Gemini-generated workflows were applied to the visual canvas, validated, saved, activated and executed successfully.

### 6.2 Workflow Explanation

The Copilot explains:

- Workflow triggers.
- Node responsibilities.
- Data flow.
- Transformations.
- Conditional branches.
- External actions.
- Expected storage behavior.
- Assumptions and limitations.

Live manual verification successfully explained the following workflow:

```text
Manual Trigger -> Transform -> Save Record
```

Gemini correctly identified the customer input fields, their transformation and the destination storage collection.

The explanation operation does not modify workflow definitions.

### 6.3 Failure Explanation

Failed execution details can be analyzed using Gemini.

The Copilot receives sanitized execution evidence, including:

- Failed node.
- Pinned workflow version.
- Error information.
- Available step inputs and outputs.
- Historical attempts.
- Completed and skipped nodes.

It produces explanations describing the failure, likely cause and suitable corrective actions.

A genuine missing-reference failure was successfully diagnosed during live Gemini verification.

### 6.4 AI-Proposed Fixes

Gemini generates proposed workflow corrections based on actual execution evidence.

Verified correction:

Original reference:

`{{start.mesage}}`

Corrected reference:

`{{start.message}}`

The proposed definition is validated before acceptance.

Proposals can correct confirmed missing references in Transform mappings, Storage data, Condition operands, AI input and an unauthenticated GET body. The server checks the same source and observed keys. It can remove an erroneous output segment or insert the body segment for observed HTTP results. A failed comparison of a numeric value and a quoted integer can receive a deterministic conversion proposal that preserves the threshold. The UI shows the before and after configuration.

Both proposal and acceptance validate the entire graph and resolved affected configuration. No changes to destinations, methods, authentication, AI operations, operators or limits are permitted. Missing business intent, ambiguous fields, service errors and unsafe writes require manual review. No external call is replayed by accepting a fix.

### 6.5 Human Approval

AI-generated fixes require explicit human approval.

Accepting a fix:

- Creates a new immutable draft.
- Preserves the active version.
- Preserves historical versions.
- Preserves failed execution records.
- Prevents duplicate acceptance.

Rejecting a fix:

- Leaves the workflow unchanged.
- Creates no new version.
- Prevents subsequent acceptance of the rejected proposal.

Actual Gemini verification confirmed that rejecting a proposal preserved Version 1 and accepting another proposal created exactly one Version 2 draft.

Repeated acceptance returned HTTP 409.

After manual activation, the corrected workflow executed successfully.

## 7. Security Evaluation

### 7.1 Credential Protection

Application credentials are encrypted using Fernet.

Implemented protections include:

- Encrypted credential storage.
- Owner-authorized credential access.
- Credential metadata-only API responses.
- Runtime ownership validation.
- Protection against deleting referenced credentials.
- Safe credential replacement.
- Protection against plaintext credential exposure.

### 7.2 Secret Redaction

Sensitive data is protected across execution records, API responses and application logs.

Redaction covers recognized sensitive fields and known credential values, including:

- API keys.
- Passwords.
- Bearer tokens.
- Authorization headers.
- Basic authentication values.
- Cookies and authentication signatures.
- Webhook tokens.
- Encoded credential values.
- Sensitive HTTP response content.

Actual controlled HTTP echo testing confirmed that known credential values were masked before appearing in execution history.

Protected runtime checkpoint data uses Fernet encryption where applicable.

Incorrect encryption keys cause safe execution failure.

### 7.3 HTTP Security

HTTP requests enforce server-side request forgery protections.

Implemented controls include:

- Destination validation.
- Private-network restrictions.
- DNS resolution checks.
- IP destination validation.
- Redirect restrictions.
- Proxy restrictions.
- Request timeouts.
- Response size limits.
- Controlled credential injection.

Local reliability demonstration endpoints require an explicit opt-in configuration.

Normal private-network restrictions remain enabled.

### 7.4 AI Security

The Copilot and AI action services use:

- Structured AI response validation.
- Bounded input sizes.
- Sanitized execution evidence.
- Persistent spending controls.
- Protection against arbitrary generated code execution.
- Restricted supported workflow operations.
- Validation of generated definitions.
- Human approval of proposed changes.

Application-managed credentials and protected runtime secrets are not intentionally included in Gemini prompts.

External content and execution evidence are treated as untrusted data.

### 7.5 Email Safety

All email demonstrations use local Mailpit.

No real customer emails were sent during development and evaluation.

Customer reply generation produces draft text rather than automatically sending it to customers.

## 8. Execution Limits and AI Spending Controls

| Configuration | Default Limit |
|---|---|
| Maximum workflow nodes | 30 |
| Maximum automatic attempts per step | 3 |
| Maximum manual retry cycles | 1 |
| Maximum additional attempts per manual cycle | 3 |
| Maximum workflow execution duration | 300 seconds |
| Maximum HTTP timeout | 15 seconds |
| Maximum AI calls per workflow execution | 10 |
| Maximum AI output tokens per request | 2,048 |
| Estimated AI spending allowance per workflow run | USD 0.10 |
| Worker ownership lease | 60 seconds |
| Worker heartbeat interval | Approximately 20 seconds |
| Maximum automatic Copilot generation corrections | 1 |

AI call and spending reservations are recorded before contacting Gemini.

Actual reported usage is reconciled when provider metadata is available.

Failed or uncertain requests retain conservative reservations.

Execution retries and worker recovery do not reset cumulative AI usage.

Copilot and individual AI node testing use their own persistent usage controls.

The application distinguishes estimated AI costs from confirmed provider billing.

## 9. Execution History and Observability

The application provides Run History and Run Details pages.

Available execution information includes:

- Workflow name.
- Workflow version.
- Run identifier.
- Trigger type.
- Execution status.
- Completed and total node counts.
- Current and failed nodes.
- Execution timestamps.
- Total execution duration.
- Individual step duration.
- Step inputs and outputs.
- Failed attempts.
- Skipped nodes.
- Interrupted attempts.
- Automatic retry count.
- Scheduled retry time.
- Manual retry allowance.
- Recovery count.
- Execution deadline.
- AI call usage.
- Input and output tokens.
- Estimated AI spending.
- Sanitized error messages.

Active executions are refreshed through frontend polling.

Stored records are available through a dedicated Records page with collection filtering and execution links.

## 10. Required Example Workflows

Five complete workflow definitions are available in the `examples/` directory.

| Example File | Purpose | Verification |
|---|---|---|
| contact_classifier.json | Classify incoming customer messages and route sales and support enquiries | Live Gemini verification passed |
| scheduled_api.json | Fetch public API data periodically and save transformed results | Live HTTP integration passed |
| customer_email.json | Extract customer information, summarize messages and generate reply drafts | Live Gemini verification passed |
| retry_demo.json | Demonstrate two failed HTTP attempts followed by successful execution | Actual HTTP retry verification passed |
| copilot_workflow.json | Demonstrate a workflow generated entirely from natural-language instructions | Actual Gemini generation and execution passed |

All five definitions passed backend validation.

### 10.1 Contact Classifier

The contact classifier receives customer messages and uses Gemini to classify them.

Verified behavior:

- Sales messages were classified correctly.
- The sales branch delivered one email to Mailpit.
- Support messages were classified correctly.
- The support branch saved the expected record.
- Conditional execution selected the correct path.

### 10.2 Scheduled Public API

The scheduled workflow successfully:

- Started automatically.
- Requested information from a public API.
- Transformed the response.
- Stored the resulting data.

### 10.3 Customer Email Processing

Live Gemini verification confirmed:

- Structured information extraction.
- Message summarization.
- Customer reply generation.
- Draft storage.

Actual generated reply:

> Could you please let me know which product model you would like information about?

The reply was stored as a draft.

No real customer email was sent.

### 10.4 Automatic Retry

A controlled HTTP endpoint returned:

```text
Attempt 1 -> HTTP 503
Attempt 2 -> HTTP 503
Attempt 3 -> HTTP 200
```

The workflow completed successfully after two scheduled retries.

### 10.5 Entirely AI-Generated Workflow

A genuine Gemini-generated workflow definition was exported without manual correction.

The exported definition passed backend validation and executed successfully through the existing Python engine.

## 11. AI Copilot Benchmark

### 11.1 Evaluation Methodology

The benchmark evaluates the Copilot's ability to convert natural-language instructions into valid, executable and functionally correct workflows.

The evaluation contains 15 predefined prompts covering:

- Simple workflows.
- Multi-action workflows.
- Conditional and branching workflows.
- Vague or incomplete instructions.

Evaluation criteria were defined before execution.

Generated workflows were evaluated for:

1. Schema validity.
2. Backend workflow validation.
3. Execution readiness.
4. Actual execution success.
5. Functional correctness.
6. Correct data references.
7. Correct action configurations.
8. Correct branching behavior.
9. AI token usage and estimated cost.

Generated workflows were not manually corrected before scoring.

Failed prompts were not replaced with easier prompts.

Automatic correction attempts were bounded by the application's existing generation policy.

### 11.2 Original Benchmark Results

| No. | Prompt Objective | Result |
|---|---|---|
| 1 | Manual greeting storage | Correct |
| 2 | Webhook city storage | Correct |
| 3 | Scheduled status recording | Invalid after automatic correction |
| 4 | Name transformation | Correct |
| 5 | Quantity transformation | Correct |
| 6 | City transformation and storage | Correct |
| 7 | Price transformation and storage | Correct |
| 8 | Score-based branching | Runnable; incorrect collection names |
| 9 | Role-based branching | Gemini HTTP 503 |
| 10 | Stock-based branching | Correct; both branches verified |
| 11 | Important notifications | Clarification requested |
| 12 | Contact synchronization | Clarification requested |
| 13 | Weekly reporting | Clarification requested |
| 14 | Feedback organization | Clarification requested |
| 15 | Lead follow-up | Clarification requested |

### 11.3 Original Benchmark Scores

| Metric | Actual Result | Target | Achievement |
|---|---:|---:|---|
| Prompts attempted | 15/15 | 15/15 | 100% |
| Schema-valid outputs | 13/15 | Not specified separately | 86.67% |
| Valid and runnable workflows | 8/15 | 13/15 | Target not achieved |
| Functionally correct workflows | 7/15 | 11/15 | Target not achieved |

The valid-and-runnable workflow rate was 53.33%.

The functional correctness rate was 46.67%.

Schema-valid outputs are reported separately from runnable workflows because a structurally valid response can still request clarification instead of producing an executable workflow.

Five vague prompts produced clarification requests. These responses avoided inventing essential configuration values but did not receive execution credit under the original evaluation criteria.

One prompt encountered Gemini HTTP 503, and one generated definition remained invalid after its automatic correction attempt.

One runnable workflow used incorrect collection names and therefore did not receive functional correctness credit.

All unsuccessful results were preserved in the benchmark evidence.

### 11.4 Benchmark Evidence

The benchmark files are available under:

```text
benchmarks/
    prompts.json
    run_benchmark.py
    results.json
    results_final.json
```

These files contain the original prompts, evaluation runner and recorded results.

An offline replay defect involving database-generated record identifiers across isolated test sessions was corrected.

Offline replay verification subsequently passed without modifying the recorded AI evidence.

### 11.5 Fresh evaluation, 17 December 2026

The original prompts, expected cases and historical results are unchanged. The fresh run used gemini-3.5-flash-lite through Interactions. All 15 prompts were attempted. No model output was edited. Both offline commands passed without changing the three JSON files. Run the backend venv Python with `benchmarks/run_benchmark.py --replay` or `--replay-final`.

| Measure | Original | Fresh | Target |
|---|---:|---:|---:|
| Accepted definitions, including incomplete proposals | 13 | 13 | - |
| Valid and runnable | 8 | 9 | 13 |
| Functionally correct | 7 | 8 | 11 |

The new trace distinguishes the structured response from the accepted draft. Fourteen final responses matched the response schema, including the rejected destination in case 15. Case 8's correction returned no response body suitable for evaluation. The older evidence has no separate response-schema trace. Its 13 refers to accepted definitions.

| # | Objective | Fresh result | Correction | USD including reserves |
|---|---|---|---|---:|
| 1 | Greeting | Correct with changed input | No | 0.001048 |
| 2 | Webhook city | Correct with changed input | No | 0.001015 |
| 3 | Scheduled status | 60-second trigger and checks record correct | No | 0.001310 |
| 4 | Rename field | Ran but added unrequested customers storage | No | 0.001351 |
| 5 | Quantity | Correct typed count | No | 0.000933 |
| 6 | City | Correct offices records | No | 0.001279 |
| 7 | Price | Correct invoices records | No | 0.001215 |
| 8 | Score | Detected scores instead of high and low. Correction returned Gemini HTTP 503 | Yes | 0.009488 |
| 9 | Role | Both admins and others correct | No | 0.001626 |
| 10 | Stock | Corrected invalid config JSON. Both empty and available correct | Yes | 0.003283 |
| 11 | Notification | Missing destination, trigger only | Yes | 0.002086 |
| 12 | Sync contacts | Local storage executed, no actual synchronization | No | 0.001655 |
| 13 | Report | Missing recipient, trigger only | Yes | 0.002249 |
| 14 | Feedback | Local storage executed, clarification absent | Yes | 0.002975 |
| 15 | Lead follow-up | Rejected unsupplied destination | Yes | 0.003413 |

The first session stopped after case 8. Only cases 9-15 continued with the first nine attempts restored to the isolated ledger. No retry of case 8 occurred. The original scoring rule assigns zero runnable and correctness credit to all five vague prompts without specified execution cases. Cases 12 and 14 ran locally for evidence only. This leaves a ceiling of ten for either metric under the frozen criteria. Both targets remain unmet.

After observing cases 4 and 12, validation was tightened to reject unrequested storage for explicit transforms and questions asking for credentials. Additional checks cover explicit numeric comparison thresholds. Mocked regressions cover these checks. No second paid benchmark or selective replacement was performed. Replay verifies the recorded execution cases, not regeneration under later instructions. The original scheduling error reported an unsupported field. The original rejected graph is unavailable, so its exact field is unknown. The new regression exercises stray sample_data, one bounded correction, scheduler acceptance and storage.

## 12. AI Usage and Estimated Cost

The original benchmark and associated live example verification reported the following usage.

| Metric | Result |
|---|---|
| AI model | gemini-3.5-flash-lite |
| Benchmark provider attempts | 18 |
| Live example AI calls | 5 |
| Reported input tokens | 10,641 |
| Reported output tokens | 6,192 |
| Estimated token-based usage cost | USD 0.018683 |
| Conservative failed-call reservation | USD 0.006915 |
| Combined budget accounting | USD 0.025598 |
| Authorized evaluation allowance | USD 0.10 |

Approximately 25.60% of the authorized evaluation allowance was accounted for.

The evaluation remained within the configured budget.

These figures represent the reported benchmark and live example verification usage, not the cumulative cost of every Gemini request made throughout project development.

Estimated usage and conservative reservations are not equivalent to confirmed provider billing.

### Additional usage for final verification

The prior USD 0.025598 left USD 0.074402. The benchmark process retained the 30-attempt ceiling and a maximum of one correction per prompt. Normal application budgets did not change.

| New work | Calls | Input | Output | Estimated USD | Reserved USD |
|---|---:|---:|---:|---:|---:|
| Fresh benchmark, including six corrections | 21 | 15,583 | 9,225 | 0.027745 | 0.007181 |
| Condition repair and two explanations | 3 | 1,747 | 791 | 0.002502 | 0 |
| Two classifications, extraction, summary and writing | 5 | 470 | 98 | 0.000388 | 0 |

Benchmark and Copilot responses reported zero thought tokens where available. The action ledger includes any thinking in output. The 503 had no usage metadata. New accounting was USD 0.037816. Cumulative accounting was USD 0.063414 of USD 0.10, leaving USD 0.036586. These are project estimates and reservations.

## 13. Automated Testing

Automated testing covered application functionality, workflow validation, execution reliability, security, AI integrations and concurrent database operations.

### 13.1 Test Coverage

Backend coverage includes:

- Authentication.
- Credential encryption.
- Dashboard APIs.
- Workflow validation.
- Cycle detection.
- Workflow CRUD operations.
- Version creation and activation.
- Manual, webhook and scheduled triggers.
- Action handlers.
- Data mapping.
- Conditional branching.
- Worker execution.
- Automatic retries.
- Manual retries.
- Webhook idempotency.
- Interrupted execution recovery.
- Worker heartbeat.
- Stale-worker protection.
- Execution deadlines.
- AI spending controls.
- Copilot generation and explanations.
- AI fix proposals.
- Proposal acceptance and rejection.
- Owner isolation.
- Secret redaction.
- Runtime checkpoint encryption.
- Example workflow validation.
- PostgreSQL concurrency.

Frontend tests cover graph operations, workflow serialization, sample output handling, data references and Copilot request handling.

### 13.2 Final Regression Results

| Verification | Result |
|---|---|
| PostgreSQL automated tests | 228 passed |
| PostgreSQL failures | 0 |
| SQLite automated tests | 216 passed |
| PostgreSQL-specific SQLite skips | 12 expected |
| SQLite failures | 0 |
| PostgreSQL concurrency scenarios | 12 passed |
| Frontend automated tests | 9 passed |
| Frontend failures | 0 |
| Django system check | Passed |
| Migration dry-run check | No changes detected |
| React production build | Passed |
| Frontend lint | Passed |
| Git operations | None during final verification |

The complete PostgreSQL regression suite achieved a 100% pass rate.

The complete SQLite regression suite passed all applicable tests.

The 12 PostgreSQL-specific tests were intentionally skipped on SQLite because PostgreSQL locking behavior cannot be accurately evaluated using SQLite.

The first full runs exposed a regression in test_credentials. The mask collector tried to decrypt an empty metadata-only credential. It now skips empty ciphertext, while dispatch rejects unusable credentials. A new test verifies a second credential is still masked. The 28 focused tests passed, then PostgreSQL completed 228 tests in 83.771 seconds and SQLite completed 228 including skips in 36.586 seconds. No migration is needed. Vite warned about the 690.09 kB JS chunk and use no memo directive.

## 14. PostgreSQL Concurrency Evaluation

Concurrency verification was performed against an isolated PostgreSQL 17.12 database using temporary portable Windows binaries.

Testing used:

- Independent database connections.
- Synchronized concurrent threads.
- Real PostgreSQL transactions.
- Database row locking.
- Existing uniqueness constraints.
- Transaction-aware Django test cases.

All twelve concurrency scenarios passed.

| Concurrency Scenario | Result |
|---|---|
| Concurrent workflow version creation | Passed |
| Concurrent worker queue claiming | Passed |
| Concurrent keyed webhook duplicate prevention | Passed |
| Concurrent unkeyed canonical payloads | Passed |
| Concurrent scheduled execution | Passed |
| Concurrent interrupted-run recovery | Passed |
| Concurrent manual retry | Passed |
| Stale-worker update protection | Passed |
| Concurrent workflow AI budget enforcement | Passed |
| Concurrent storage uniqueness | Passed |
| Concurrent AI fix proposal acceptance | Passed |
| Concurrent Copilot spending reservations | Passed |

Verification confirmed that competing operations do not create duplicate workflow versions, duplicate executions, duplicate stored records or duplicate accepted proposals.

The test database was restricted to localhost and isolated from the hosted Neon application database.

No permanent PostgreSQL installation or paid testing resource was required.

## 15. Browser and Manual Integration Testing

Actual Chrome verification covered the visual editor, application navigation, workflow management, execution history and Copilot functionality.

| Scenario | Result |
|---|---|
| Authentication and protected routes | Passed |
| Dashboard and sidebar navigation | Passed |
| Visual workflow creation | Passed |
| All nine node types | Passed |
| Node repositioning and deletion | Passed |
| Visual connections | Passed |
| Conditional branching and joins | Passed |
| Cycle prevention | Passed |
| Visual data picker | Passed |
| Nested and typed references | Passed |
| Individual node testing | Passed |
| Storage preview | Passed |
| Credential masking | Passed |
| Version creation | Passed |
| Historical version inspection | Passed |
| Version restoration | Passed |
| Activation and deactivation | Passed |
| Visual workflow execution | Passed |
| Run History and Records | Passed |
| AI workflow generation | Passed during live integration verification |
| AI workflow explanation | Passed |
| AI failure explanation | Passed |
| AI fix generation | Passed |
| Accept and Reject Fix | Passed |
| Corrected workflow execution | Passed |
| HTTP integration | Passed |
| Mailpit delivery | Passed |
| Worker recovery | Passed |

Some final browser regression scenarios reused previously captured genuine Gemini responses to avoid unnecessary provider requests. Live Gemini verification was performed separately.

### 15.1 Manual Customer Data Workflow

A workflow named Customer Data Test was created using the visual interface.

Workflow structure:

```text
Customer Input
      |
      v
Transform Customer Data
      |
      v
Save Customer Data
```

Sample input:

```json
{
  "name": "Nikhil",
  "email": "nikhil@example.test",
  "message": "I need product information",
  "score": 85
}
```

Stored output:

```json
{
  "customer_name": "Nikhil",
  "customer_email": "nikhil@example.test",
  "customer_message": "I need product information",
  "customer_score": 85
}
```

Actual execution results:

| Metric | Result |
|---|---|
| Workflow status | Success |
| Completed nodes | 3/3 |
| Total execution duration | 3,645 ms |
| Manual Trigger duration | 411 ms |
| Transform duration | 477 ms |
| Save Record duration | 799 ms |
| Automatic retries | 0 |
| AI calls | 0 |
| Storage collection | customers_test |
| Stored record ID | 2 |

The Records page confirmed successful database storage.

### 15.2 Manual Version Management

Manual verification confirmed:

- Version 1 was activated.
- Saving Version 2 left Version 1 active.
- Restoring Version 1 created Version 3.
- Version 1 remained active after restoration.
- Historical definitions were preserved.

### 15.3 Manual Workflow Explanation

Live Gemini successfully explained the Customer Data Test workflow.

The response accurately described its manual trigger, customer field transformation and storage destination.

Reported usage:

| Metric | Result |
|---|---|
| Input tokens | 473 |
| Output tokens | 182 |
| Thinking tokens | 0 |
| Estimated cost | USD 0.000597 |

A separate manual workflow generation request encountered Gemini HTTP 503. The application correctly displayed a provider-unavailability message and preserved the applicable spending reservation.

Successful live generation was established through separate integration and benchmark executions.

### Final integration observations

- Actual Chrome on temporary SQLite verified registration, logout and login, sidebar navigation, credential creation, replacement and deletion, all nine palette entries, trigger drag, node movement, connection, picker insertion, node testing, validation, save, activation, deactivation, undo, branching and joining, record inspection and run details. One deliberately disconnected draft produced HTTP 400 and the corresponding console resource error. A first synthetic password resembled its username and was rejected. The harness then used an independent password and selected the older version's enabled undo control.
- Chrome replayed the recorded fresh generation for Apply to Canvas, activation and execution. A separate browser run used live Gemini for a Condition reference typo, Explain Failure and Explain Workflow. Suggest Fix changed start.mesage to start.message. Acceptance created v2. After explicit activation it succeeded while failed v1 remained. Rejecting the deterministic threshold conversion left the other flow at v1. AI-input and HTTP repairs were covered by synthetic regression tests.
- Both contact messages were delivered twice with reversed JSON key order. Two live Gemini classifications produced one Mailpit message and one support record. The live extraction returned Demo Customer, demo@example.test and null phone. The stored reply asked which product model the customer wanted. Mailpit stayed at one message. The public scheduled GET stored the title and false completion flag. The unchanged exported greeting stored Hello.
- The launcher refused pending migrations and duplicate startup. One test harness attempted to call Django after deliberately killing the supervised worker. The harness now restarts the launcher first. A separate SQLite request returned 500 during concurrent writes. SQLite now acquires its write lock at transaction entry. The repeated queue request returned 202 in 32 ms. The dashboard responded in 16 ms during the nine-second GET. Timings are single observations.
- Workers were terminated during an eligible GET after storage and during retry backoff. The first run showed one before record, an interrupted GET and successful second GET. The second run preserved its deadline and completed on request three. Chrome showed recovery history, three failed fixture attempts and successful manual retry on attempt four. The scheduler accepted a due tick after restart. No automatic replay of uncertain POST or SMTP writes was attempted in live tests. Controlled regressions verify both blocks.
- Initial queue wait counts toward the deadline. Tests cover shorter limits, expired retries, remaining HTTP timeout, recovery and AI reservations. OS-level DNS and network delays remain possible.
- Owner-scoped masking checks known secrets in samples, execution and history. Tests cover recognized URL and Base64 encodings, redacted Copilot traces and masking before provider dispatch. Benchmark files were checked for configured keys and database password without printing them. This cannot guarantee detection of arbitrary unknown secrets.
- All temporary services were stopped. No Neon connection, real email delivery or application credential edit was used.

## 16. Defects Identified and Corrected

Development and integration testing identified several defects that were corrected.

| Defect | Correction |
|---|---|
| Invalid AI output validation after budget refactoring | Preserved the prepared Pydantic response model |
| Missing manual retry counter increments | Corrected persistent retry accounting |
| Malformed recovery counters | Strengthened checkpoint and recovery validation |
| Inconsistent checkpoint history | Added execution history consistency checks |
| Underestimated partial AI usage | Corrected conservative reservation reconciliation |
| PostgreSQL test connection errors | Used transaction-aware test cases for worker execution tests |
| Invented AI output references | Strengthened generated-reference validation |
| Stale node test outputs | Added dependency-based invalidation |
| Rejected ordinary Gemini explanation text | Preserved valid sanitized explanations without weakening credential protection |
| Generic Gemini request errors | Added safe provider-status and timeout reporting |
| Visual node UUID redaction | Preserved required node identifiers in sanitized Copilot context |
| Benchmark replay record ID mismatch | Corrected replay comparison across isolated database sessions |

Actual failed trials and unsuccessful provider requests were retained in the evaluation records rather than being treated as successful results.

## 17. One-Command Application Startup

A root-level launcher was implemented.

After completing the documented prerequisites, dependencies, environment configuration and database migrations, the application can be started using:

```powershell
python start.py
```

The launcher starts:

- Django backend.
- React frontend.
- Background execution worker.
- Workflow scheduler.
- Local Mailpit service.

Startup verification confirmed:

- Required services started successfully.
- Duplicate startup was prevented.
- Unapplied migrations were detected.
- Startup errors were reported clearly.
- Child processes were stopped during shutdown.
- Environment credentials were not printed.

The launcher does not silently install software or apply migrations against an existing application database.

## 18. Evaluation Limitations

The evaluation established the implemented functionality and reliability of AutomateFlow within the tested environments.

The following limitations apply:

- The Copilot benchmark achieved 9/15 runnable workflows and 8/15 functionally correct workflows, below the assignment targets of 13/15 and 11/15.
- Vague instructions sometimes produce clarification requests instead of executable workflows.
- Gemini availability and response quality depend on external provider conditions.
- AI-generated workflow definitions require validation before execution.
- AI-proposed automatic repair currently focuses on confirmed missing-reference problems.
- Estimated AI costs may differ from actual provider billing.
- External HTTP writes and SMTP operations cannot universally guarantee exactly-once execution.
- Blocking DNS and network operations may delay application-level deadline enforcement.
- PostgreSQL concurrency testing establishes local database behavior rather than hosted Neon networking or connection-pooling performance.
- Extended production-scale load testing was outside the evaluation scope.
- Arbitrary unknown secrets embedded in ordinary free text cannot always be detected automatically.
- The production frontend build produced non-blocking bundle-size and dependency-directive warnings.

These limitations are reported to accurately distinguish verified behavior from unsupported guarantees.

## 19. Evaluation Artifacts

| File or Directory | Purpose |
|---|---|
| README.md | Project overview, setup and startup instructions |
| DESIGN.md | Architecture, execution model and design decisions |
| EVALS.md | Implementation evaluation and verification results |
| DEMO.md | Demonstration recording instructions |
| examples/ | Exported workflow examples and reliability demonstrations |
| benchmarks/prompts.json | Original evaluation prompts |
| benchmarks/run_benchmark.py | Benchmark execution and evaluation logic |
| benchmarks/results.json | Original AI benchmark evidence |
| benchmarks/results_final.json | Fresh outputs, corrections, runs, provider failures and usage |
| backend/tests/ | Backend regression and concurrency tests |
| frontend/tests/ | Frontend regression tests |
| tools/reliability_server.py | Controlled HTTP reliability demonstration server |
| start.py | One-command application launcher |

## 20. Final Evaluation Summary

AutomateFlow implements a complete visual workflow automation application with a custom Python execution engine, persistent background processing and AI-assisted workflow management.

The evaluation demonstrated:

- Visual creation and execution of workflows.
- Three workflow trigger types.
- Six workflow action types.
- Four AI action operations.
- Visual data mapping and individual node testing.
- Immutable version management.
- AI-generated workflows and explanations.
- Human-approved AI corrections.
- Automatic and manual retries.
- Duplicate webhook prevention.
- Recovery after actual worker process interruption.
- Credential encryption and secret redaction.
- Persistent execution and AI spending controls.
- Concurrent PostgreSQL operation safety.
- Five validated and successfully integrated example workflows.
- One-command application startup.

Final recorded results:

| Evaluation Area | Result |
|---|---|
| PostgreSQL regression tests | 228/228 passed |
| SQLite regression tests | 216 passed, 12 expected skips |
| PostgreSQL concurrency scenarios | 12/12 passed |
| Frontend regression tests | 9/9 passed |
| Required example workflows | 5/5 verified |
| AI benchmark prompts attempted | 15/15 |
| Schema-valid final AI responses | 14/15 |
| Accepted drafts | 13/15 |
| Valid and runnable AI workflows | 9/15 |
| Functionally correct AI workflows | 8/15 |
| One-command startup | Verified |
| Actual worker restart recovery | Verified |
| Security and reliability integration | Verified |

AutomateFlow successfully demonstrates custom workflow execution, visual automation, AI-assisted workflow generation, human-controlled corrections and persistent execution reliability.

The automated regression and concurrency results establish the reliability of the tested application functionality. The AI benchmark results also identify measurable limitations in natural-language workflow generation, particularly when instructions are incomplete or ambiguous.

All evaluation results are reported using actual automated tests, recorded provider responses, controlled integration tests and manual application verification.