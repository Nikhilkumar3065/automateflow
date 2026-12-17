
# AutomateFlow – Evaluation Report

## 1. Project Information

- Project: AutomateFlow
- AI Model: gemini-3.5-flash-lite
- AI Provider: Google Gemini
- AI API: Interactions API
- Backend: Django and Django REST Framework
- Frontend: React and Vite
- Database: Neon PostgreSQL
- Evaluation Date: December 15, 2026

## 2. Phase 1 – Foundation Evaluation

### Automated Tests

| Test Category | Total | Passed | Failed |
|---|---:|---:|---:|
| Authentication | 11 | 11 | 0 |
| Credential Encryption | 6 | 6 | 0 |
| Dashboard and Ownership | 3 | 3 | 0 |
| Total | 20 | 20 | 0 |

- Success Rate: 100%
- Execution Time: 26.805 seconds
- Test Database: Isolated in-memory SQLite

### Infrastructure Verification

| Component | Result |
|---|---|
| Django System Check | Passed |
| PostgreSQL Connection | Passed |
| Database Migrations | Passed |
| Database Tables | 19 verified |
| Django Admin | Passed |
| Mailpit SMTP | Passed |
| Configured Fernet Key | Passed |
| Gemini API Connection | Passed |
| Gemini Structured JSON | Passed |
| Pydantic Validation | Passed |
| React Production Build | Passed |

### Frontend Verification

| Test | Result |
|---|---|
| User Login | Passed |
| Dashboard Statistics | Passed |
| Dashboard Refresh | Passed |
| Authentication Persistence | Passed |
| Logout | Passed |
| Protected Routes | Passed |
| User Registration | Passed |
| Invalid Login Handling | Passed |

Production build time: 4.34 seconds.

## 3. AI Model Smoke Test

Model: gemini-3.5-flash-lite

Input:
Classify the customer message:
"I want to purchase your product."

Expected category: sales

Actual output:

```json
{
  "category": "sales"
}
```

- API Connection: Passed
- Structured Output: Passed
- Schema Validation: Passed
- Classification Correctness: Passed

## 4. Workflow Engine Reliability Evaluation

Pending implementation and testing.

Required evaluations:

- Automatic retry and backoff
- Duplicate webhook prevention
- Worker restart recovery
- Execution time limits
- AI spending limits
- Cycle detection passed in Phase 2.2, including direct and indirect cycles and valid joins.
- Credential redaction
- Retry from failed step

PostgreSQL-specific concurrency and recovery tests
will be conducted against an isolated test database.

## 5. AI Copilot Benchmark

Pending implementation.

- Total Prompts: 15
- Valid and Runnable Target: At least 13/15
- Correct Without Manual Fixes Target: At least 11/15

Actual benchmark results will be recorded after
the AI copilot has been implemented and evaluated.

## 6. Example Workflow Evaluation

| Workflow | Status |
|---|---|
| Contact Classification | Pending |
| Scheduled Public API | Pending |
| Customer Email Processing | Pending |
| HTTP Retry Demonstration | Pending |
| Copilot Generated Workflow | Pending |

## 7. Current Conclusion

The application foundation has been implemented
and verified successfully.

All 20 automated foundation tests passed.

The custom workflow engine, visual workflow editor,
AI copilot, reliability evaluations and final
end-to-end testing remain pending.

## 8. Workflow management evaluation, 16 December 2026

| Django tests | Passed | Failed |
|---|---:|---:|
| Foundation | 20 | 0 |
| Schema and graph validation | 22 | 0 |
| Workflow APIs | 9 | 0 |
| Total | 51 | 0 |

The final isolated in-memory SQLite suite ran in 29.371 seconds.
Django system checks passed and the migration dry run found no changes.
The API tests include rejection of a cyclic saved version while preserving the active version.
The normal server started with PostgreSQL and returned HTTP 401 for an anonymous workflow request.
PostgreSQL concurrency remains untested because no isolated PostgreSQL test database was configured.

The React production build passed in 5.97 seconds. Lint reported one existing unused catch parameter in Dashboard.jsx.

Headless Chrome passed the workflow management scenario against a separate in-memory SQLite server with a temporary user.
It verified protected routing, login, creation, metadata editing, starter loading, invalid and valid validation,
saving and activating v1, saving v2, viewing read-only history, restoring v1 as v3 with v1 still active,
deactivation, deletion, dashboard counts and logout. The test automatically accepted confirmations.
The browser server was started before the final input validation refinements, which were checked by the Django suite.
No existing Neon account was used. Workflow execution remains pending.

## 9. Execution, worker and triggers, 16 December 2026

| Django tests | Passed | Failed |
|---|---:|---:|
| Prior phases | 51 | 0 |
| Executor, queue, triggers and history | 34 | 0 |
| Total | 85 | 0 |

The final in-memory SQLite run took 26.215 seconds. An earlier test caught a final step timestamp later than the run finish. Both now use the same completion timestamp. Django checks passed and the migration dry run found no changes. The normal configuration resolved to PostgreSQL after restoring the environment.

The React production build passed in 3.72 seconds. Lint reported the existing unused catch parameter in Dashboard.jsx.

Headless Chrome, Django and separate run_worker --once processes used a temporary file-backed SQLite database. Six real runs produced five successes and one expected failure.

| Scenario | Observed result |
|---|---|
| Manual | Queued before worker startup, then successful with one recorded trigger step. Run Details refreshed automatically. |
| Version pinning | A queued v1 used its original sample after v2 activation. The next run used the v2 sample. |
| Unsupported HTTP | Successful trigger followed by a failed HTTP step. No external request. |
| Dashboard | Three successful runs and one failure at the checkpoint before webhook and schedule tests. |
| Webhook | Owner displayed, copied and hid the URL. An external JSON POST returned 202. The worker completed the run. History masked a sensitive field and Django withheld the webhook path. |
| Schedule | A three-second schedule advanced after one accepted occurrence. Deactivation stopped further runs. Zero enabled schedules remained. |
| History | List, details, refresh, workflow navigation and terminal results verified. |

No isolated PostgreSQL database was available for concurrent version, queue or schedule testing. The browser checks used one-shot workers. Continuous production operation, interrupted-run recovery, webhook deduplication, retries, external handlers, action timeouts and full credential handling remain unverified or deferred.

## 10. Action handlers, step tests and branching, 16 December 2026

The final isolated in-memory SQLite suite passed 131 of 131 tests in 35.323 seconds. The 85 earlier tests were retained. HTTP failure cases now use a denied loopback destination, and the former unsupported condition case checks selected and skipped steps. The 46 new tests include mocked transports, schema rejection, credential protection, mapping, step tests, joins and storage. Django reported no system issues or migration changes. The normal database vendor resolved to PostgreSQL after testing. The React build passed in 5.67 seconds and lint completed without warnings.

| Integration | Observed result |
|---|---|
| Public HTTP | JSONPlaceholder task 1 fetched, transformed and saved with a boolean completed value |
| Gemini sales | 59 input, 6 output, estimated USD 0.000033. Mailpit received the synthetic message. Storage skipped. |
| Gemini support | 60 input, 11 output, estimated USD 0.000046. One support record saved. Email skipped. |
| Final extraction, summary and writing example | Three calls, 304 input, 76 output, estimated USD 0.000282. A follow-up question was stored. |
| Browser AI Test Step | One classification, 83 input, 11 output, estimated USD 0.000053. No version created. |
| Chrome | Login, protected redirect, dashboard, draft editing, credential add/edit/replace/delete, blocked referenced deletion, transform and condition tests, missing data, both join paths, skipped statuses, history, run details, record filtering, viewing and logout passed. |
| Controlled HTTP | The isolated endpoint accepted the replacement synthetic key. Encryption and absence of the key in run data and worker output were checked. Foreign access was tested by API tests. |

The counts above describe individual examples. Initial sandbox network calls failed. An early live draft run stopped at summarization after extraction (66 input and 32 output reported, estimated USD 0.005994 including the unresolved reservation). Two subsequent complete trials used 210/92 and 283/70 input/output tokens with estimates USD 0.000294 and USD 0.000261. Their drafts incorrectly suggested a brochure had been sent or attached. The revised example asks for a product model and passed a fresh run. No draft was sent. Human review remains necessary.

All integration data used temporary SQLite databases. The browser database was removed and verification services stopped. Mailpit was verified through its local API. No isolated PostgreSQL concurrency or prolonged worker testing was performed. Phase 2.10 and later reliability work remain pending.

## 11. Retry, webhook delivery and recovery, 16 December 2026

The final SQLite suite passed 160 of 160 tests in 26.405 seconds, including 131 existing and 29 new tests. Django reported no system issues and no migration changes. The restored application settings resolved to PostgreSQL. The React build passed in 3.46 seconds and lint reported no issues.

An initial 156-test run had one failure and four errors. Extracting the AI budget check had left the Pydantic model out of scope. Returning it with the prepared request fixed validation. The next 156-test suite and the expanded final suite passed. AI retry and SMTP uncertainty checks used mocks or simulated interruption. No real Gemini or customer email was needed.

### Separate process and local HTTP verification

The verification used a temporary file-backed SQLite database, the local HTTP fixture, Django, Vite and independent worker processes. The fixture received real requests. It returned 503 twice and then 200 on /retry, and three 503 responses on /fail. The successful run recorded one trigger, three HTTP attempts, one transform and one stored record. Exhaustion stopped after three attempts without a record.

| Scenario | Observation |
|---|---|
| Backoff persistence | Abrupt worker exit during the first wait preserved the same run. Restart completed attempts two and three without repeating the trigger. |
| Real GET interruption | A separate worker exited immediately during a slow HTTP request after the first record committed. Its lease was still valid. A replacement marked attempt 1 interrupted and completed GET attempt 2, transform and final storage. There was one record per storage node. |
| Real POST interruption | The fixture received one POST. The worker exited during the request. Recovery kept the interrupted attempt and failed the run with an uncertainty warning. |
| Heartbeat | In a separate slow GET trial the worker retained a valid lease after the original six-second test lease elapsed. The request succeeded on its first attempt without recovery. |
| Duplicate delivery | The browser retrieved the protected URL. External POSTs returned 202, 200 with the same run ID, then 409 for changed JSON. Database checks found one event, one run and one stored record. The Django log withheld the path. |
| Chrome | Login, Run History, previous attempt failures, live retry polling through success, exhaustion, both recovery outcomes, webhook instructions, Refresh, Back to Run History, Open Workflow and logout were exercised. |

The isolated interruption and heartbeat tests used six-second leases, with abrupt process exit during the request. No successful step was edited to simulate an interruption. Normal leases remain 60 seconds. In a separate 22.88-second continuous worker trial using the normal lease, 12 claims processed eight logical runs, including four scheduled successes. An unrelated run finished before the first retry. Measured waits were 2.48 and 4.31 seconds for the successful retry workflow, and 2.43 and 4.40 seconds for exhaustion. Another job completed after exhaustion. The worker handled a keyboard interrupt and exited cleanly. All test schedules were disabled. This was a short functional check.

The verification servers stopped and the temporary browser database was removed. No Neon records were changed. An isolated PostgreSQL database was unavailable, so concurrent acceptance, queue claiming, version creation, scheduling, recovery and stale-worker locking still need PostgreSQL verification. The terminal state of arbitrary external writes cannot be inferred from lost responses. Blocking calls can delay timeout enforcement. Manual retry, full limit hardening and further secret redaction remain deferred.

## 12. Phase 2.13 through 2.16, 16 December 2026

The starting workspace passed 172 SQLite tests in 66.734 seconds, including 12 beyond the previous 160. Five additional tests cover malformed recovery counts, expired queued retries, incomplete usage above the reservation, inline and encoded secrets, and actual timeout arguments at a mocked HTTP transport. The final suite passed 177 of 177 in 29.212 seconds. Django check found no issues and makemigrations --check --dry-run found no changes. Vite built in 5.28 seconds and lint exited 0.

Review found that accepting manual retry omitted the retry counter increment. Incomplete Gemini metadata could also understate costs when the known portion exceeded the reservation. Both were corrected. Resume checks now reject inconsistent trigger history, invalid recovery counts and attempts beyond the cycle allowance.

### Isolated integration

Tests used temporary file-backed SQLite, separate Django, Vite and worker processes, a loopback HTTP fixture and Mailpit. A real worker was killed during a slow GET after storage. A replacement recovered after a six-second test lease, retained an interrupted attempt and finished with one record. A separate GET succeeded on attempt three, stored one record and sent one message to local Mailpit. Webhook submissions returned 202, 200 and 409. A separate loopback echo server returned a synthetic API key. History and checkpoint assertions confirmed masking.

The failing GET returned three 503 responses. Headless Chrome opened Run Details with a synthetic authenticated session, checked the deadline and estimated cost, clicked Retry from Failed Step and automatically accepted the confirmation after capturing its text. The API returned 202. Polling displayed success on attempt four alongside previous failures. One record was stored. An expired claim was rejected in the executor. Two workflows each allowed one mocked Gemini call and blocked the next on call count or cost. There was no live Gemini request.

The first harness lacked an API test client. After initializing it, initial browser trials disconnected or reached login. Waiting for Chrome startup and initializing session storage on the application origin resolved these issues. The final integration run exited successfully. No schedules were created. Test listeners stopped and a fresh settings process reported PostgreSQL. Neon was not used.

No separate PostgreSQL test database was identified. Concurrent version creation, claims, webhook and schedule acceptance, recovery, manual retry, stale-worker fencing, AI reservations and storage uniqueness remain unverified on PostgreSQL. SQLite cannot establish those locking guarantees. Deadline checks cannot forcibly interrupt every blocking call. Secret detection cannot identify arbitrary unknown values in free text.

## 13. Phase 2.16 PostgreSQL verification, 16 December 2026

The nine outstanding scenarios passed on portable PostgreSQL 17.12 on Windows. The local cluster listened only on 127.0.0.1 and used a temporary role and password. Before migration the harness checked Django's PostgreSQL vendor, database name, server address, port, role, listener, data directory and absence of any non-template database except postgres. The generated test name differed from the application database name. No Neon connection was used. Startup trials encountered a Windows token error, an inherited output pipe timeout and an address comparison that included the network prefix. Each stopped before tests. The successful harness checked the host address separately.

The focused suite passed twice, first in 7.222 seconds and again in 11.986 seconds. Separate sessions reported distinct backend process IDs. The checks observed sequential versions 1–3, a single queue winner with the winning transaction held open, webhook responses 202 and 200 for one event, one schedule advance, one recovery with the completed trigger preserved, one accepted retry and one 409, rejection of stale ownership updates, one retained reservation per mocked AI race and one storage row for matching or conflicting writes.

The first full PostgreSQL run reported 15 errors in 34.853 seconds. The worker command closed the connection inside the enclosing APITestCase transaction. Subsequent tests in that class inherited a closed connection. Switching ExecutionTests to APITransactionTestCase preserved the assertions and let the command reconnect. No application locking changes were needed.

The final PostgreSQL run passed 186 of 186 in 66.465 seconds, including the nine concurrency tests. SQLite passed the existing 177 and skipped the nine PostgreSQL-specific tests in 34.316 seconds. Django system and migration checks passed. React built in 6.07 seconds and lint exited 0. The temporary cluster stopped, the portable files were removed and normal settings resolved to PostgreSQL. These results cover local PostgreSQL semantics. Hosted Neon networking and pooling were outside this verification.

## 14. Visual workflow editor, phases 3.1 through 3.3

Django check passed. The migration dry run found no changes. With DB_ENGINE set to sqlite for the test process, Django ran 186 tests in 31.096 seconds, with 177 passes and nine PostgreSQL-only skips. No isolated PostgreSQL installation was located for this frontend change. The previous PostgreSQL result above is historical. Both Node tests in frontend/tests/graph.test.js passed. They exercise graph conversion, missing positions, transient state exclusion, connections, branches, joins and cycles. Production build and lint passed. Vite warned about chunk size and a dependency directive.

Headless Chrome used a temporary SQLite database, synthetic user and dedicated loopback ports 18346 and 18347. Initial default-port login attempts failed and could not be matched to the temporary server log. Only dedicated-port runs count as browser verification. Login, dashboard, workflow creation, synthetic HTML drag/drop events for all nine palette entries, node deletion, click-add, pointer repositioning and connection succeeded. Manual sample data fed a Save Record step. The worker processed the activated version and Run History showed Success. Records listed demo #1 for that run. After a second save and reload, latest was v2 and active was v1.

A second run exercised schedule, HTTP, email and AI inputs, displayed a synthetic credential name without its secret marker, loaded a saved positionless trigger, edited condition and transform fields, connected both branches, deleted an edge and compared the draft JSON before save and after reload. The strings matched after JSON parsing and serialization. No real email, external HTTP action or AI request was executed. Browser coverage did not exhaust every field, AI operation or navigation warning.

The first straight-line branch trial registered four edges. With the branches repositioned vertically in a fresh Chrome tab, the five expected edges appeared. Both branch paths targeted the same final node. Attempting a cycle and reusing an occupied output each showed a rejection and left five edges. Validation succeeded. Deleting and reconnecting the first edge restored five. The saved and reopened graph matched, including positions, configs and branch handles.

## 15. Data picker, canvas tests and visual history, 16 December 2026

Django check and migration dry run passed. The complete SQLite suite ran 186 tests in 40.971 seconds, with 177 passes and nine PostgreSQL-specific skips. No database changes were made and PostgreSQL was not rerun. The two existing and five new frontend tests passed. Coverage includes ancestor selection, conditional availability, sample invalidation, nested indexes, masked containers, expected schemas, storage previews and typed or embedded insertion.

Headless Chrome ran against a temporary SQLite database and dedicated loopback services. Synthetic graphs were loaded using Advanced JSON and edited visually. Restoring focus to the browser tab fixed the first automation attempt. Picking people.0.score from the trigger produced the numeric value 42 in Transform. Only the trigger was offered there. The observed result was selectable in Save Record. Preview testing left zero WorkflowRun, StepRun and StoredRecord rows. A deliberately missing reference returned an error and changing the upstream mapping cleared observed data.

Chrome tested Condition, an authenticated HTTP GET against an isolated loopback fixture using the existing HTTP_TEST_URL test setting, and real SMTP delivery to local Mailpit. The response masked the echoed test key and sensitive token. The picker omitted the masked path and warned about a branch-dependent source at a join. The embedded email subject resolved to Hi Demo. A separate Mailpit listener could not start because an existing instance already served port 1025. Its inbox on port 8025 confirmed the synthetic message. The existing instance was left running. No live Gemini request was made. AI field expectations were checked locally and existing automated AI tests remain separate from live provider verification.

Chrome confirmed v1 activation, v2 save, read-only v1 inspection and confirmed restore as v3 with v1 still active. A v1 run queued before deactivation finished successfully afterward. The run button disappeared on deactivation. Run History reported v1 success and the record detail showed numeric score 42. Final counts were one run, three steps and one stored record. Navigating away from another edited draft displayed a discard warning.

After removing the isolated browser build and temporary scripts, npm run lint exited cleanly and npm run build succeeded in 3.11 seconds. Vite reported a 685.67 kB JavaScript bundle and a React compiler dependency directive warning. The final frontend suite passed all seven tests.

## 16. Copilot and integration, phases 3.7 to 3.12, 16 December 2026

Django checks and the migration dry run passed. SQLite ran 204 tests in 48.764 seconds with 193 passes and 11 PostgreSQL-only skips. The nine frontend tests, lint and production build passed. Vite reported the large bundle and dependency directive warnings.

Live testing used a dedicated SQLite file, synthetic token and loopback services. Ten Copilot reservations reached the configured daily call limit. Five gemini-3.5-flash-lite responses reported 2,727 input, 1,687 output and zero thought tokens, estimated USD 0.005036. The first sandbox attempt, workflow explanation and three fix attempts reported Gemini request failed with no usage. Their USD 0.032740 in reservations is an upper estimate. These errors did not establish a provider quota diagnosis. A separate confirmed editor AI step classified the purchase sentence as sales with 83 input and 11 output tokens, estimated USD 0.000053.

Simple generation produced a manual greeting and storage. Branch generation produced both condition handles but incorrectly inserted an output segment before score. Added known-output and manual path checks and a regression test. Live branching was not repeated after the fix. The vague request returned a manual-only draft and clarification questions. In headless Chrome a reference-based proposal was applied, a node renamed, the graph validated, saved and activated. After scrolling the node into view the automation could select it. The Python worker stored hello in messages. Dashboard, Workflows, Credentials, Run History and Records loaded. A separate worker run fetched synthetic loopback HTTP data, delivered to local Mailpit (inbox subject Local synthetic37) and stored the response text.

A real Save Record failure referenced start.mesage instead of start.message. Gemini identified the failed attempt and typo. Live explanation of the workflow and live proposal decisions remain unverified. Chrome was used to correct the mapping manually. Saving v2 left v1 active. Explicit v2 activation and a new worker run stored Synthetic. The original v1 definition and failed execution remained unchanged. Deterministic provider mocks cover proposal generation, rejection, acceptance, replay and stale conflicts, activation and corrected execution. No real customer delivery or Neon connection was used.

Portable PostgreSQL 17.12 passed all 204 tests in 113.331 seconds, including independent-session races for Copilot call reservations and duplicate acceptance. The harness checked the loopback address, port, listener, role, database, data directory and initial database list before running tests. Both temporary clusters stopped and the portable files were removed.

## 17. Phase 3 follow-up verification, 16 December 2026

One fresh synthetic user and a dedicated SQLite file were used. Migrating copilot to 0001 added exactly copilot_copilotcall and copilot_fixproposal. Existing rows compared equal across the user, workflows, version and failed run. No normal application database migration was run.

In headless Chrome, Gemini generated four nodes and three edges. Apply to Canvas, validation, save and activation succeeded. The direct reference {{node_trigger.score}} passed the known-field check. Worker runs stored score 8 only in high and score 5 only in low. Explain Workflow on active v1 returned HTTP 503. Workflow and version snapshots matched afterward. Explanation accuracy remains unverified.

The worker failed genuinely on {{start.mesage}}. Explain Failure correctly identified attempt 1, the save node and the observed message key. Two live proposals changed only the mapping to {{start.message}} in collection verified. Chrome displayed the diff. Reject left only active v1. Accept on the second proposal opened a two-node draft v2 with v1 still active. Replaying acceptance on each decided proposal returned HTTP 409. The corrected definition validated. After explicit activation and a new run in Chrome, the worker stored {"message":"Synthetic"}. The v1 definition, failed run and all original attempts matched their original snapshot.

The gemini-3.5-flash-lite ledger reached ten attempts. Four successes reported 2,014 input tokens, 1,395 output tokens and zero thought tokens, estimated USD 0.004093. Six HTTP 503 responses (three generation, two proposal and one workflow explanation) returned no usage. USD 0.040237 remained reserved for them. No further calls were made.

Django checks and migration dry run passed. SQLite ran 204 tests in 45.844 seconds with 193 passes, 11 expected skips and zero failures. Nine frontend tests, lint and production build passed with existing bundle size and dependency directive warnings. PostgreSQL 204/204 is historical. Models and transaction code were unchanged. Temporary services stopped and verification files were removed.

## Explain Workflow correction, 16 December 2026

A valid structured answer returned HTTP 400 before the fix because the entire response was rejected whenever sanitization changed any field. The redactor even masks the words “basic customer” as possible Basic authorization. The original reported response was unavailable, so its exact match is unknown. Display-only explanations now retain sanitized text. Tests cover partial masking, credentials, blank text, fully masked output and null characters. Generation, diagnosis, repair and budgets retain their existing checks.

The authenticated explain API returned HTTP 200 for an isolated SQLite Customer Data Test draft. Gemini accurately described the manual name and city input, Transform mapping and Save Record into customers. No version was created. Three bounded gemini-3.5-flash-lite attempts included two provider failures with no token metadata and USD 0.012388 reserved in total. The successful call reported 295 input, 171 output and zero thought tokens, estimated USD 0.000516.

SQLite ran 206 tests in 27.541 seconds with 195 passes, 11 expected PostgreSQL skips and no failures. All nine frontend tests, lint and production build passed. Existing bundle size and dependency directive warnings remain.
