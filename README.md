# Contract Intelligence Hub MVP

## About

A contract workspace with a local AI agent. Register an agreement, ask which provision controls a payment or renewal, inspect the quoted wording, compare versions, and turn the answer into a review task. A human decides whether to create that task. Only an authorized reviewer can record an approval or a signature received outside the system.

[Run locally](#run-locally) · [Agent design](#how-the-agent-works) · [Screenshots](#screenshots) · [Benchmark results](#verification-and-performance) · [Original proposal](docs/Contract-Intelligence-Hub-Proposal.pdf) · [Requirements and pilot plan](docs/EVALUATION.md) · [License](LICENSE)

**What changed from the prototype** — The MVP adds a real local MiniLM encoder, stored semantic vectors, multi-step tool selection, conflict checks, task confirmation, a versioned playbook, a password-required pilot mode and a reproducible evaluation dashboard. It runs without a paid AI service. The UI shows the steps the agent took, the evidence it used and where a human decision is needed.

**Validation result** — The agent made 22 correct decisions on 24 new synthetic cases. The earlier retrieval approach made 18. The agent's top citation was correct on all 18 answerable questions. It also returned related text for two questions the documents could not answer. The [benchmark report](docs/BENCHMARKS.md) shows both misses and explains why citation fidelity alone can be misleading.

**Use synthetic data for demonstration.** Demo mode opens a legal reviewer account and allows role switching. Anyone who can reach it can choose that role. Keep it on loopback. Pilot mode adds controls, but enterprise identity, storage encryption, a security assessment, approved company content and business sign-off remain deployment prerequisites. The app gives review assistance, never legal advice.

![Overview with portfolio growth, upcoming deadlines and recent agreements](docs/screenshots/overview.png)

## What you can do

| Area | Working behavior |
| --- | --- |
| Overview | See the accessible portfolio, cumulative registrations, outstanding reviews, missing metadata, expiries within 90 days and upcoming actions. Select a card to open its register view. |
| Agreements | Search by party, title, category, unit, department, owner, law, reviewer, action or context. Narrow by status, type and business unit. Use **Unsigned**, **Overdue** and **Missing metadata** to check filing gaps. |
| Intake | Register PDFs, DOCX documents or UTF-8 text. Inspect extracted fields, OCR confidence and the beginning of the first page before saving. Preserve the exact uploaded bytes and SHA-256 digest. |
| AI agent | Search exact phrases or ask a question across accessible current versions. Inspect quoted passages with title, counterparty, status, version, page and passage number. Open a result to highlight the wording. |
| Review | Inspect a summary of provisions, possible obligations, missing clauses, differing wording, automatic renewals and potential conflicts. Compare with a governed position or another accessible agreement. |
| Precedents | Filter standards, exceptions, negotiated outcomes, superseded positions and unverified records. Read the decision context before considering reuse. |
| Drafting | Generate a draft from the services or NDA structure and the latest playbook language and deal inputs. Download the original text for review. Record a proposed amendment with rationale and source references. |
| Workflow | Assign an owner, reviewer, next action and due date. Submit for review, request changes, approve, record an external signature, or retire a record. Inspect version history and audit events. |
| Deadlines | See outstanding actions, notice windows and upcoming expiries in date order. The bell indicates a deadline within seven days or an overdue action. Reminders appear inside the app. |
| Confirmed tasks | Create multiple source-linked tasks from agent proposals. Adjust the action, choose the business owner or reviewer, set a date and record completion. |
| Playbook | Legal can revise 14 positions, record authorization evidence and publish an immutable-by-API revision. Inspect historical wording and effective timestamps. |
| Evaluation | Switch among synthetic suites, compare the agent with baseline search, inspect confidence and latency metrics, and review missed cases. |

## Run locally

Tested on Linux with Python 3.12, Node.js 24, npm 11, SQLite with JSON and FTS5, Poppler and English Tesseract. Use Python 3.12 and a current Node 22.12+ or 24 release. For Debian or Ubuntu, install the system packages below in addition to Node and Python.

```sh
sudo apt-get install python3-venv poppler-utils tesseract-ocr tesseract-ocr-eng fonts-dejavu-core
git clone --branch Contract-Intelligence-Hub-MVP https://github.com/LeowBrandon/Contract-Intelligence-Hub.git
cd Contract-Intelligence-Hub
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
npm ci
npm run build
CIH_DEMO=1 python -m uvicorn api.main:app --host 127.0.0.1 --port 8765
```

Open `http://127.0.0.1:8765` in a local browser. FastAPI serves the compiled UI and the API from the same origin. Build the UI before starting the API. The server looks for `dist/` at import time. Run commands from the repository root.

The model is installed with `npm ci`. It stays on the server. Keep `node_modules/@maycombhq/embed-model/` available to the Python process, even when serving a production UI build. Model assets are verified by SHA-256 on startup. The API fails closed if assets are missing or if no sign-in mode is selected. Verify readiness at `/api/health`.

**Development** — Keep the API on port 8765 and run `npm run dev` in another terminal for Vite hot reload. Both Vite dev and preview proxy `/api` to the local backend. Use a single backend process because sessions live in memory. Service restarts end sessions and preserve database records.

**First launch** — A fresh demo database receives 32 fictional agreements, including a two-version services agreement. Dates are relative to initialization. The demo names, amounts, signatures and precedents are invented. Screenshots reflect the capture date. Existing database contents take precedence on subsequent launches.

## Five-minute walkthrough

1. Open **Overview** and select **Expiring soon**. Inspect the filtered records, then use **Deadlines** to distinguish action due dates, notice dates and expiry dates.
2. In **AI agent**, choose “What liability cap was agreed with Linear?” In the initial sample this returns **MYR 24,000**. Open the passage. The active selection is version 2. Change the version selector to version 1 to see the earlier MYR 12,000 wording. The record is under review, so the quote alone does not establish an executed commitment.
3. Switch back to version 2. In **Review**, select a passage to locate it in the source. Open **Clauses**, choose Liability and select a precedent. Inspect its outcome label, context and wording. An exception in a prior transaction does not establish a current standard.
4. Select **Propose amendment**. This fills in an editable comment with sample text, reasoning and a passage reference. Review or change it before recording it. The original file remains unchanged.
5. Open **Draft agreement**, select a template and complete the title, party, owner and scope. The sample uses Malaysian law. **Original v1** downloads a plain-text draft marked for review. Under **Workflow**, select **Move to Under Review**, enter a rationale and record the decision. Only the designated legal reviewer can approve and record signature evidence.
6. Use **Details** to upload a revised file. The previous original remains retrievable. The latest version returns to Draft with its signature and precedent designation cleared. Verify carried-forward metadata against the new source before resubmission.
7. Select the account avatar, sign out and switch to Sales or System admin. Compare register counts and search access. The administrator gets system activity without automatic contract access.

### Follow the agent through a decision

1. Under **AI agent**, scope the question to Linear's Master Services Agreement. Choose **Compare versions**. Open a removed passage to inspect the earlier version. The diff compares extracts and can show formatting changes.
2. Go back and choose **Review risks**. Review the current policy label, evidence, proposed language and missing provisions. A missing clause flag calls for checking the full original.
3. Under **Suggested task**, edit the wording, choose the reviewer or business owner and select the due date. A proposed action has no effect until you select **Confirm task**. See the task in **Review queue** and **Deadlines**. Select its title to return to the original citation. Complete it when the follow-up is finished.
4. Try **Upcoming renewals** with all accessible agreements selected. The sample differentiates expiry, automatic renewal language and renewal notice dates. With the initial dates the 90-day window contains four potential automatic renewals and five notice dates.
5. Ask about an unsupported term. Inspect the abstention or review any retrieved quotation critically. Use **Exact phrase** to check literal words. Use the thumbs controls on the run to give feedback. The application does not train on user activity.
6. Open **Evaluation** and choose **Validation**. Compare the accuracy and abstention bars. Check the failed questions and their first passages. The page uses the saved synthetic test run and never evaluates your organization's documents automatically.

### Try a new intake

Save the following synthetic text as `demo.txt`, then choose **New agreement**. Check the proposed values and set an appropriate business unit, department and next action. The parser recognizes explicit field labels with a colon and ISO dates. Unrecognized fields require manual entry.

```text
Title: Sample hosting agreement
Counterparty: Cedar Example
Owner: Mei Tan
Effective date: 2027-01-01
Expiry date: 2027-12-31
Renewal notice date: 2027-12-01
Contract value: MYR 84000
Governing law: Malaysia

Cedar Example shall provide a monthly uptime report.
The contract renews automatically unless written notice is given.
Liability is capped at MYR 84000.
Schedule B: TBD
```

## Screenshots

Captured by the browser test against a fresh, isolated database. Select an image for its full size.

### Question with a supporting source

![The cited response and navigation to version two of the source](docs/screenshots/assistant.png)

### Review and compare

![Highlighted liability clause alongside automatic renewal and liability findings](docs/screenshots/review.png)

### Agent comparison and evidence-linked tasks

![Added and removed passages from two versions with a proposed follow-up](docs/screenshots/comparison.png)

### Quality and efficiency dashboard

![Validation metrics, response times and missed questions](docs/screenshots/evaluation.png)

<details>
<summary>Mobile overview and agent</summary>

<img src="docs/screenshots/mobile.png" alt="Mobile portfolio" width="340">
<img src="docs/screenshots/mobile-agent.png" alt="Mobile agent result and task confirmation" width="340">

</details>

## How the agent works

The MVP uses a bounded agent with a pretrained neural encoder and explicit controls around its tools. A run can change course after a search, open a source to check conflicts, abstain or propose a task. Responses use quotations and deterministic summaries. No free-form language model is required. The agent cannot run shell commands, invoke arbitrary URLs, approve agreements or send files.

```mermaid
flowchart TD
  Q[Question and optional agreement] --> ACL[Session and document permissions]
  ACL --> Plan[MiniLM and intent rules]
  Plan --> Search[Keyword and semantic retrieval]
  Plan --> Date[Date and renewal checks]
  Plan --> Doc[Review, obligations, summary or version comparison]
  Search -->|no evidence| Retry[One alternate legal phrase]
  Search --> Inspect[Check scope, units and possible conflicts]
  Retry --> Inspect
  Date --> Verify[Verify source references]
  Doc --> Verify
  Inspect --> Verify
  Verify -->|insufficient| Stop[Ask for clarification or abstain]
  Verify -->|supported| Result[Cited passages and run details]
  Result --> Suggest[Optional proposed task]
  Suggest -->|explicit confirmation| Guard[Recheck actor, source revision, policy and expiry]
  Guard --> Queue[Task register and audit history]
```

### Planning and tool boundaries

- **Access first.** The API rejects source requests by management and technical administrators. It narrows the remaining records by role, unit, classification, selected ID and recognizable party name. The agent only sees authorized source data. Select an explicit document when similar names or multiple contracts make the party ambiguous.
- **Choose an operation.** Explicit operation cues handle date windows, version comparisons, summaries and common review requests. For less explicit requests, MiniLM embeds the query and compares it with descriptions of five tools. Factual questions favor lookup. A comparison, summary, obligation scan or review requires one agreement. An unavailable scope returns the same evidence warning as an unknown one.
- **Observe and adapt.** The agent can retry a failed lookup once with alternate terminology. For selected numeric topics it reads the full current source again to check for competing caps, expiry dates or payment periods. A conflict response surfaces the alternatives and suggests human reconciliation. A missing historical version leads to a stop.
- **Verify.** Each returned citation is checked against the stored record, version, page, passage and quotation. Related renewal language is checked too. This establishes text provenance. It cannot establish whether a passage completely answers a question.
- **Human action gate.** A suggested task points to the first verified citation. It is bound to the requesting role, record revision, playbook revision and an opaque single-use token. Confirmation expires after 15 minutes. The server rechecks access inside a write transaction. A changed source, policy update or second submission requires a new run. Completing a task does not approve the agreement.
- **Accountability.** Run details show tool names and observations. The elapsed time is cumulative inside the agent, excluding HTTP transport and final audit writes. The server logs action type and outcome. The short-lived run table holds proposal metadata and optional feedback. Entries older than 24 hours are purged on subsequent runs. The app does not retain a transcript of questions.

### Semantic retrieval and confidence

The server loads the FP32 ONNX export of **all-MiniLM-L6-v2** and the matching WordPiece tokenizer from the pinned Apache-2.0 data package [@maycombhq/embed-model](https://www.npmjs.com/package/@maycombhq/embed-model). The package supplies model data, not a hosted service. [Encoder code and digests](api/semantic.py) pin the expected artifacts. The client bundle contains neither the model nor the document vectors.

Intake groups passages by length and encodes batches of up to 24. Attention-mask mean pooling and L2 normalization produce 384-dimensional vectors. Storing each vector as 16-bit floats takes 768 bytes before database overhead. Existing sources are indexed at startup. Search joins authorized IDs and current versions first, then scores vectors in blocks of 512. A query uses two CPU threads per ONNX session and an in-memory cache for the fixed routing prompts. Text longer than 256 tokens may be truncated for embeddings. The text index retains the whole stored passage.

The hybrid rank combines cosine similarity, overlapping contract concepts, an FTS5 hit and shared words. Some questions require specific qualifiers. Selected monetary questions require a currency and number in the same passage. The retriever can return up to five near matches. **Match confidence** is a bounded ranking heuristic from the top score and margin. Scores below 55% abstain. The UI warns about weaker matches below 80%. Conflict and multi-record ambiguity suppress the score. The percentage does not estimate the probability that a legal conclusion is correct. [Scoring and calibration](docs/BENCHMARKS.md) document the formula and results.

The earlier keyword and concept approach remains at `/api/ask` for comparison. Exact phrase mode uses that endpoint's literal path, scans accessible current passages case-insensitively and returns up to 100 matches. The optional local Ollama selector in the legacy endpoint is disabled for benchmarks and is separate from the new agent.

### Files, versions and metadata

- **records** holds a current JSON register entry keyed by a random ID. It includes category, counterparty, department, business unit, owner, reviewer, classification, dates, value with currency, governing law, lifecycle, signature, physical location, digitisation status, next action and precedent context. Values are labels, with no conversion or portfolio currency aggregation.
- **versions** stores immutable-by-API source bytes, filename, digest, extracted pages, author and timestamp per record and version. The current register metadata applies across the lineage. It is not a historical field snapshot. Changing unit or classification affects visibility of the whole record, including past versions.
- **chunks** holds passage text and locations. A database trigger adds each new passage to the FTS5 search index. A current-version filter keeps superseded file content out of standard searches. Reviewers can inspect older versions explicitly.
- **events** records logins, retrieval counts, registrations, reads, downloads, changes, notes, version uploads and decisions. Updates and the corresponding events share a transaction. A revision counter rejects stale edits with HTTP 409. Reopen the record and reconcile changes before resubmitting.
- Demo and pilot databases default to `.data/demo.sqlite` and `.data/pilot.sqlite`. The Git ignore rules exclude local state, dependencies, environment files and compiled output. This file contains the originals and extracted text in readable form. Restrict filesystem access and protect any backups.

### Intake and OCR

The server checks extensions and file signatures, rejects empty uploads, limits each source to 10 MiB and rejects more than 400,000 extracted characters. PDF intake accepts up to 50 pages. Poppler extracts text by page. Pages with fewer than 24 word characters are rasterized for English Tesseract OCR. The UI shows the mean reported word confidence for OCR pages. A high value does not guarantee correct amounts or dates.

DOCX intake reads the main document XML, including paragraph text in tables. It rejects detected VBA projects and main XML above 8 MB. DOCX and TXT use one logical page because page layout depends on the rendering software. Headers, footnotes, tracked changes, complex tables, handwriting and mixed text/scanned pages need separate verification. Source display uses extracted text. Download the original for authoritative formatting. Legacy binary DOC files must first be converted to DOCX.

The preview and final save each parse the upload. This avoids trusting browser-supplied extraction results but doubles parsing work. Use small samples. Parser timeouts apply per subprocess. Optional ClamAV scanning rejects flagged files and fails closed on scanner errors. There is no hardened parser sandbox. The server also limits extracted text to 12,000 line breaks and indexed sources to 5,000 passages.

### Reading source references

Questions and search use the latest uploaded version by default, even if it is still a draft. Confirm status and signature before relying on the wording. Select **Original** for the authoritative bytes. Page references are PDF page numbers or a single logical page for DOCX and TXT. The two-part passage locator identifies the extracted segment and its subsegment, not a legal section number. Long segments split at 900 characters. A repeated quotation may highlight its first occurrence on the page. The date tool checks source dates against register dates. Do not infer that absence from the results means no obligation exists.

### Review, precedent reuse and decisions

The Summary tab groups the first detected passage for each topic. Review flags include missing provisions, wording changes, possible unlimited exposure, automatic renewals, incomplete schedules and certain conflicting limits or dates. The obligations tool extracts likely duties from wording, with no independent determination of responsibility. A record supports a primary next action plus multiple confirmed agent tasks.

**Playbook governance.** The starter positions are unverified. In pilot mode Legal must revise and approve the playbook before drafting or recording approval. Under **Playbook → Revise positions**, inspect every position and enter authorization evidence. Approval publishes a new effective version with author, UTC timestamp and evidence. **History** retains earlier versions. Services drafts use payment, liability, termination, renewal and governing law. NDA drafts use confidentiality and governing law. The structure is fixed. Template outputs contain the policy version, deal inputs and a draft watermark in text. Changes apply to future drafts and reviews. Previously uploaded bytes remain unchanged.

Precedents are independently labeled **Approved Standard**, **Approved Exception**, **Negotiated Outcome**, **Superseded** or **Unverified**. Approval labels require an approved or active agreement. An exception does not become a playbook position. Suggested amendments are editable workflow comments. The system does not sign, send or autonomously approve anything.

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> UnderReview: Submit
    UnderReview --> Draft: Return for revision
    UnderReview --> Approved: Human approval
    Approved --> SignedActive: Record external signature
    SignedActive --> Expired
    SignedActive --> Terminated
    SignedActive --> Superseded
```

Legal reviewers may archive a non-archived record. Uploading another source starts a new draft. Expiry calculations do not change lifecycle automatically. Evidence is recorded as human-entered text. The app does not verify digital signatures, send agreements, execute contracts or grant approval autonomously.

## Roles and configuration

| Account key | Demo identity | Scope and permitted actions |
| --- | --- | --- |
| legal | Alex Morgan | All units and classifications. Register, compare, export, label and decide as the designated legal reviewer. |
| owner | Mei Tan | Technology, Internal and Confidential. Register, edit, upload, export, comment and submit for review. |
| sales | Daniel Lee | Commercial Internal records. View details and use retrieval. No original-file export. |
| finance | Maya Chen | Finance Internal records. View details and use retrieval. No original-file export. |
| management | Sam Wong | Internal approved or signed/active metadata with selected fields withheld. No document details, retrieval or original downloads. |
| admin | Ravi Kumar | Recent system activity only. No register contents, source search or document downloads. |

| Variable | Default | Purpose |
| --- | --- | --- |
| `CIH_DEMO` | unset | Set to `1` only for a synthetic demonstration. Mutually exclusive with configured credentials. |
| `CIH_DB` | mode-specific | Optional SQLite path. Separate demo and pilot mode markers prevent accidental role switching on a pilot database. Never use the same data file for both. |
| `CIH_EMPTY` | unset | Any nonempty value skips initial demo seeding. The pilot starts empty. |
| `CIH_PASSWORDS` | unset | Pilot sign-in uses a private JSON object mapping enabled role keys to passwords of at least 12 characters each. Unlisted roles cannot log in. Include legal to govern templates and decisions. |
| `CIH_SCAN` | unset | Set to `clamav` to invoke a separately installed and maintained `clamscan` on intake. Disabled by default. |
| `CIH_OLLAMA_MODEL` | unset | Optional local-only model for the older search API. Leave unset for the MVP agent and measurements. |

**Pilot mode** — Unset `CIH_DEMO`, provide `CIH_PASSWORDS` through a private process secret manager, use a separate data directory and start the same Uvicorn command without the demo prefix. The server rejects a missing mode. This local password arrangement represents six fixed role identities, not a corporate directory. No role passwords should appear in the repository, shell history or screenshots. The development server is for loopback only. Do not expose it directly to an untrusted network.

Sessions are in memory for eight hours with HTTP-only SameSite Strict cookies. HTTPS requests set Secure. State changes require `X-Hub: 1`. The pilot limits failed sign-in attempts per client address. Service restarts end sessions. A corporate deployment requires named SSO identities, MFA, a revocation mechanism, secure transport and review of proxy trust settings. Pilot accounts represent roles, so audit attribution is to a configured role identity.

**Visibility matters across versions.** The current agreement access rules apply to all previous files, audit notes and tasks. Review any classification or unit change for its effect on historical access. A BU owner cannot reduce a Confidential record to Internal. Original downloads are limited to Legal and the scoped BU owner.

### API and source map

Interactive API documentation is at `/docs` on the running server. Use the web UI for sign-in and mutations.

| Module | Responsibility |
| --- | --- |
| [api/main.py](api/main.py) | Session, register, preview, intake, search, detail, download, version and decision routes |
| [api/storage.py](api/storage.py) | SQLite setup, transactions, FTS5, access policy, original bytes and synthetic fixtures |
| [api/intake.py](api/intake.py) | Parsing, OCR, field detection and file checks |
| [api/intelligence.py](api/intelligence.py) | Concept vocabulary, citations, date filters, playbook comparison and flags |
| [api/agent.py](api/agent.py) | Planning, adaptive lookup, date and version tools, conflict handling and verification |
| [api/semantic.py](api/semantic.py) | Local inference, embedding persistence, startup indexing and scoped vector retrieval |
| [api/workflow.py](api/workflow.py) | Playbook lineage, feedback and confirmation gates |
| [api/backup.py](api/backup.py) | Transactionally consistent backup and digest verification |
| [evaluation](evaluation/) | Synthetic corpora, API benchmark runner, initial and final evidence |
| [src/main.tsx](src/main.tsx) | Navigation, login, account switching and workspace state |
| [Dashboard](src/Dashboard.tsx), [Editor](src/Editor.tsx), [Assistant](src/Assistant.tsx), [Review](src/Review.tsx) | Portfolio, intake, cited retrieval and human workflow screens |

## Verification and performance

In the activated virtual environment, install the additional test dependencies. The browser harness uses a system Chromium executable or a Playwright-managed Chromium. Install the latter with `python -m playwright install chromium` if necessary.

```sh
python -m pip install -r requirements-test.txt
npm test
python -m evaluation.run
npm run build
python tests/browser.py
```

The benchmark writes [evaluation/results.json](evaluation/results.json). Rebuild after changing the report because Vite bundles the Evaluation screen as a separate lazy-loaded chunk. The [first challenge run](evaluation/initial.json) stays available for comparison. To update the gallery with synthetic data run `python tests/browser.py --capture`. Each harness uses an isolated database.

| Check | Observed result |
| --- | --- |
| API and integration tests | 19 passed. Includes real MiniLM inference, PDF OCR, DOCX, role isolation, approval evidence, policy history, stale and replayed task rejection, file integrity and a backup restore drill. ClamAV and the optional Ollama interface were mocked. |
| Chromium walkthrough | Passed. Mobile search, answer citation, source highlight, version comparison, task confirmation and completion, evaluation, playbook approval, registration, draft export and account switching. |
| Clean build | npm ci, TypeScript, Vite, npm audit and Python package consistency checks passed. About 86 kB compressed entry JavaScript, 5 kB CSS and a 48 kB local font. Evaluation adds about 10 kB compressed JavaScript on demand. |
| Fresh validation | 22/24 correct decisions, 18/18 top citations correct on answerable cases, 4/6 correct abstentions. The baseline made 18/24 correct decisions. |
| Confidence | Validation Brier score 0.029 and five-bin expected calibration error 0.0423 on 19 returned, scored responses. Small samples and selective scoring limit interpretation. |
| Tool and review checks | 14/14 development routing cases, one conflict scenario with both passages retrieved, 13 obligation examples with F1 of 1.0 and five exact fields from one clean synthetic scan. |
| Warm API timing | Agent median 15.07 ms, p95 22.48 ms, 60.72 requests/s with one client. Four clients reached 115.55 requests/s with p95 51.46 ms. The baseline was faster. These are small in-process measurements. |

See [BENCHMARKS.md](docs/BENCHMARKS.md) for denominators, scoring rules, model limits, runtime tradeoffs and failure examples. The proposal's 90% target requires a representative company-approved test set scored by authorized reviewers. Synthetic scores do not constitute that sign-off.

## Operator notes and release boundary

The SQLite store uses WAL with full synchronization and serialized writes within one server process. Do not copy just the main SQLite file while the service is running. The following command creates a new backup using SQLite's backup API, checks database integrity, verifies original-file digests and checks embedding lengths. It refuses to overwrite an existing destination.

```sh
python -m api.backup .data/demo.sqlite .data/demo-backup.sqlite
```

Protect and encrypt backup media independently. Test a restore using a separate copy and an isolated service with the same mode. Confirm role restrictions, register counts, source retrieval and agent results. Never commit databases or credentials. The backup includes confidential data, vectors and audit history.

The MVP is appropriate for a controlled demonstration. Production rollout still requires corporate authentication, encrypted storage, reliable malware scanning, hardened parsing, retention and legal hold policies, monitored recovery, tamper-resistant logs, representative accuracy testing and counsel-approved language. See the [requirements evaluation](docs/EVALUATION.md) for the proposed deployment sequence.

## License

Copyright © 2026 LeowBrandon. **All rights reserved.** See [LICENSE](LICENSE). Third-party dependencies retain their respective licenses. The original proposal retains its own markings and is included as the supplied reference document.
