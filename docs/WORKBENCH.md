# Interactive workbench and Gemini

Use /demo and the existing owner token from Render Environment. This is a synthetic, disposable environment, not a production store for real people. Edit or import the provisional perception snapshot, validate, then commit through the actual memory ledger. An event is immutable after submission: a new observation uses a new event ID; retrying an unchanged request reuses the idempotency key. For correcting a belief use Feedback, not overwriting evidence.

Gemini is optional. Add GEMINI_API_KEY as a secret in Render, set PRISM_GEMINI_ENABLED=true only when you authorize provider calls (which may incur charges), and optionally PRISM_GEMINI_MODEL to an available Gemini model. Default is gemini-3.5-flash. PRISM_GEMINI_CALLS_PER_HOUR defaults to 20, per process, and is not a billing cap. Set spending and usage controls with Google. Never enter a key in the UI. Each external request requires explicit opt-in. Do not submit real personal data; Google may process inputs under its API terms.

The deterministic engine commits and retrieves before advisory generation; Gemini cannot modify memory, set confidence, grant permissions or execute actions. Model citations must refer to supplied, approved, general-scope synthetic memories. Extraction creates drafts only, requiring owner review before a separate authenticated write. Provider errors are visible and do not roll back a successful deterministic write.

The Worklet 1 mapping is still provisional, and the original neural baseline and benchmark blockers remain. Free Render does not provide durable local storage. Use the existing SQLite local runtime for persistence; permanent hosted production requires durable storage and backup, privacy review, real Worklet 1 contracts and real model validation. No paid hosting resources are created by this release.

Endpoints: GET /v1/workbench/status, POST /v1/workbench/validate, POST /v1/workbench/run, POST /v1/workbench/reason, POST /v1/workbench/extract. All require owner authentication. The run route requires Idempotency-Key.

## Snapshot-specific results

The snapshot editor leaves the retrieval question blank by default. Automatic analysis uses only the submitted structured predicates; custom questions are optional. The response separately reports current-event memory receipts, with source-event evidence IDs, and relevant retrieved memories. A partial JSON import starts from empty fields rather than the meeting demo. New candidate evidence is visible in the receipt without granting approval or sending it to Gemini. The reasoning tab requires a user-entered question, and uses conservative meaningful-term matching with split predicate names. Frozen benchmark results and legacy API retrieval remain unchanged. Provider errors now display sanitized status-specific diagnostics. Configuration alone does not verify a live Gemini request.
