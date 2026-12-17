# Example workflows

Use the [root setup and import steps](../README.md) with an isolated SQLite file. In PowerShell, `Get-Content -Raw examples/retry_demo.json | Set-Clipboard` copies a definition. Replace the filename for other examples. Each file contains nodes and edges. Use a new workflow for each. For manual examples choose **Run Workflow**, inspect the default sample, choose **Run Workflow** again, then **View Run**.

| File | Input and expected effect |
|---|---|
| contact_classifier.json | Activate and POST the two synthetic messages below. Sales should arrive in Mailpit at sales@example.test. Support should appear in Records under support. One classification call per event before retries. |
| scheduled_api.json | No manual input. Every 60 seconds, GET JSONPlaceholder /todos/1, map title and completed to title and done, then save in tasks. Requires internet. Click **Deactivate** after the first run. |
| customer_email.json | Manual sample asks for a brochure for demo@example.test. Extract fields, summarize, write a question and store the draft in drafts. Three AI steps, no email step. |
| retry_demo.json | Manual sample Demo. Start the local fixture below. Expect HTTP 503 twice and a successful third GET, followed by a reliability record. |
| copilot_workflow.json | Unedited graph from [benchmark](../benchmarks/results.json) prompt 1, “Manually save the input message (sample Hello) as message in greetings.” Manual sample Hello creates a greetings record. Execution requires no AI call. |

Choose **Show Webhook URL → Copy Webhook URL**. Keep the clipboard private. Each key represents one delivery.

```powershell
$url = Get-Clipboard
Invoke-RestMethod -Uri $url -Method Post -ContentType 'application/json' -Headers @{'Idempotency-Key'='sale-1'} -Body '{"name":"Demo","message":"Can I buy your product?"}'
Invoke-RestMethod -Uri $url -Method Post -ContentType 'application/json' -Headers @{'Idempotency-Key'='help-1'} -Body '{"name":"Demo","message":"I cannot log in. Please help."}'
Remove-Variable url
Set-Clipboard -Value 'cleared'
```

For reliability examples, set `$env:AUTOMATEFLOW_RELIABILITY_DEMO='1'` **before** starting the app. In another terminal run `python tools/reliability_server.py`. Only the fixed loopback demo URLs are allowed. retry_exhaustion.json fails three times then **Retry from Failed Step** succeeds on the fourth request. recovery_demo.json delays the first GET for nine seconds. See [DEMO.md](../DEMO.md). Stop the fixture with Ctrl+C and close the demo session afterward.

Gemini calls consume budget. Stop on provider 503 or quota errors. See [EVALS.md](../EVALS.md) for the distinction between mocked AI actions and live generation.
