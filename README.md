# Contract Intelligence Hub Prototype

## About

A web workspace for registering agreements, finding the wording behind an answer, comparing terms and recording human review decisions. A user can move from an upcoming deadline to the exact clause, check a previous version, propose an amendment and leave a dated decision in the same record.

[Original ten-page proposal](docs/Contract-Intelligence-Hub-Proposal.pdf) · [Requirements evaluation and pilot plan](docs/EVALUATION.md) · [Run locally](#run-locally) · [Screenshots](#screenshots) · [License](LICENSE)

**Prototype for synthetic data.** The default launch opens a demo legal reviewer account and allows role switching. Anyone who can reach this demo can choose that role. Keep the server on loopback. Do not upload real agreements, use these examples as legal guidance or deploy this configuration to the public internet.

![Overview with portfolio growth, upcoming deadlines and recent agreements](docs/screenshots/overview.png)

## What you can do

| Area | Working behavior |
| --- | --- |
| Overview | See the accessible portfolio, cumulative registrations, outstanding reviews, missing metadata, expiries within 90 days and upcoming actions. Select a card to open its register view. |
| Agreements | Search by party, title, category, unit, department, owner, law, reviewer, action or context. Narrow by status, type and business unit. Use **Unsigned**, **Overdue** and **Missing metadata** to check filing gaps. |
| Intake | Register PDFs, DOCX documents or UTF-8 text. Inspect extracted fields, OCR confidence and the beginning of the first page before saving. Preserve the exact uploaded bytes and SHA-256 digest. |
| Assistant | Search exact phrases or ask a question across accessible current versions. Inspect quoted passages with title, counterparty, status, version, page and passage number. Open a result to highlight the wording. |
| Review | Inspect a summary of provisions, possible obligations, missing clauses, differing wording, automatic renewals and potential conflicts. Compare with a sample fallback or another accessible agreement. |
| Precedents | Filter standards, exceptions, negotiated outcomes, superseded positions and unverified records. Read the decision context before considering reuse. |
| Drafting | Generate a draft from sample services or NDA language and deal inputs. Download the original text for review. Record a proposed amendment with rationale and source references. |
| Workflow | Assign an owner, reviewer, next action and due date. Submit for review, request changes, approve, record an external signature, or retire a record. Inspect version history and audit events. |
| Deadlines | See outstanding actions, notice windows and upcoming expiries in date order. The bell indicates a deadline within seven days or an overdue action. Reminders appear inside the app. |

## Run locally

Tested on Linux with Python 3.12, Node.js 24, npm 11, SQLite with JSON and FTS5, Poppler and English Tesseract. Use Python 3.11 or later and a current Node 22.12+ or 24 release. For Debian or Ubuntu, install the system packages below in addition to Node and Python.

```sh
sudo apt-get install python3-venv poppler-utils tesseract-ocr tesseract-ocr-eng fonts-dejavu-core
git clone --branch Contract-Intelligence-Hub-Prototype https://github.com/LeowBrandon/Contract-Intelligence-Hub.git
cd Contract-Intelligence-Hub
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
npm ci
npm run build
python -m uvicorn api.main:app --host 127.0.0.1 --port 8765
```

Open `http://127.0.0.1:8765` in a local browser. FastAPI serves the compiled UI and the API from the same origin. Build the UI before starting the API. The server looks for `dist/` at import time. Run commands from the repository root.

**Development** — Keep the API on port 8765 and run `npm run dev` in another terminal for Vite hot reload. Both Vite dev and preview proxy `/api` to the local backend. Use a single backend process because sessions live in memory. Service restarts end sessions and preserve database records.

**First launch** — A fresh database receives 32 fictional agreements, including a two-version services agreement. Dates are relative to initialization. The demo names, amounts, signatures and precedents are invented. Screenshots reflect the capture date. Existing database contents take precedence on subsequent launches.

## Five-minute walkthrough

1. Open **Overview** and select **Expiring soon**. Inspect the filtered records, then use **Deadlines** to distinguish action due dates, notice dates and expiry dates.
2. In **Ask assistant**, choose “What liability cap was agreed with Linear?” In the initial sample this returns **MYR 24,000**. Open the passage. The active selection is version 2. Change the version selector to version 1 to see the earlier MYR 12,000 wording. The record is under review, so the quote alone does not establish an executed commitment.
3. Switch back to version 2. In **Review**, select a passage to locate it in the source. Open **Clauses**, choose Liability and select a precedent. Inspect its outcome label, context and wording. An exception in a prior transaction does not establish a current standard.
4. Select **Propose amendment**. This fills in an editable comment with sample text, reasoning and a passage reference. Review or change it before recording it. The original file remains unchanged.
5. Open **Draft agreement**, select a template and complete the title, party, owner and scope. The sample uses Malaysian law. **Original v1** downloads a plain-text draft marked for review. Under **Workflow**, select **Move to Under Review**, enter a rationale and record the decision. Only the designated legal reviewer can approve and record signature evidence.
6. Use **Details** to upload a revised file. The previous original remains retrievable. The latest version returns to Draft with its signature and precedent designation cleared. Verify carried-forward metadata against the new source before resubmission.
7. Select the account avatar, sign out and switch to Sales or System admin. Compare register counts and search access. The administrator gets system activity without automatic contract access.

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

<details>
<summary>Mobile dashboard and agreement list</summary>

<img src="docs/screenshots/mobile.png" alt="Narrow-screen dashboard and stacked register rows" width="390">

</details>

## How the prototype works

```mermaid
flowchart LR
  UI[React + TypeScript] --> API[FastAPI]
  API --> ACL[Session and access checks]
  ACL --> Intake[Validation and extraction]
  Intake --> Store[(SQLite records, originals and events)]
  Store --> Index[FTS5 passages]
  ACL --> Scope[Accessible record and version IDs]
  Scope --> Query[Scoped retrieval]
  Index --> Query
  Query --> Rank[Term and concept ranking]
  Rank -. optional .-> Model[Local Ollama selection]
  Rank --> Evidence[Cited extracts]
  Model --> Evidence
  Evidence --> UI
  ACL --> Decisions[Human decisions]
  Decisions --> Store
```

### Files, versions and metadata

- **records** holds a current JSON register entry keyed by a random ID. It includes category, counterparty, department, business unit, owner, reviewer, classification, dates, value with currency, governing law, lifecycle, signature, physical location, digitisation status, next action and precedent context. Values are labels, with no conversion or portfolio currency aggregation.
- **versions** stores immutable-by-API source bytes, filename, digest, extracted pages, author and timestamp per record and version. The current register metadata applies across the lineage. It is not a historical field snapshot. Changing unit or classification affects visibility of the whole record, including past versions.
- **chunks** holds passage text and locations. A database trigger adds each new passage to the FTS5 search index. A current-version filter keeps superseded file content out of standard searches. Reviewers can inspect older versions explicitly.
- **events** records logins, retrieval counts, registrations, reads, downloads, changes, notes, version uploads and decisions. Updates and the corresponding events share a transaction. A revision counter rejects stale edits with HTTP 409. Reopen the record and reconcile changes before resubmitting.
- The default database is `.data/hub.sqlite`. The Git ignore rules exclude local state, dependencies, environment files and compiled output. This file contains the originals and extracted text in readable form. Restrict filesystem access and protect any backups.

### Intake and OCR

The server checks extensions and file signatures, rejects empty uploads, limits each source to 10 MiB and rejects more than 400,000 extracted characters. PDF intake accepts up to 50 pages. Poppler extracts text by page. Pages with fewer than 24 word characters are rasterized for English Tesseract OCR. The UI shows the mean reported word confidence for OCR pages. A high value does not guarantee correct amounts or dates.

DOCX intake reads the main document XML, including paragraph text in tables. It rejects detected VBA projects and main XML above 8 MB. DOCX and TXT use one logical page because page layout depends on the rendering software. Headers, footnotes, tracked changes, complex tables, handwriting and mixed text/scanned pages need separate verification. Source display uses extracted text. Download the original for authoritative formatting. Legacy binary DOC files must first be converted to DOCX.

The preview and final save each parse the upload. This avoids trusting browser-supplied extraction results but doubles parsing work. Use small samples. Parser timeouts apply per subprocess. No malware scanner or hardened document sandbox is included.

### Retrieval and answer quality

1. The API resolves a session and filters the register by role, unit and classification. An optional document ID further narrows this set. Candidate selection uses the allowed IDs and current versions. Hidden rows do not enter ranking, model context, quotes or totals.
2. **Exact phrase** performs case-insensitive substring matching within those passages. It shows up to 100 results and a total. A phrase spanning two passages needs a shorter query.
3. **Ask a question** expands terms through 14 English domain concepts, retrieves FTS5 candidates and scores sparse term and concept vectors by cosine similarity, with additional weight for the counterparty and exact wording. The local approach handles selected synonyms such as exposure and liability. It has no general-purpose embedding model. It ranks at most eight final answer candidates and abstains when no candidate qualifies.
4. An optional local model can select existing passage IDs. Returned prose is never used as a quote. A malformed response or unreachable model falls back to local matching with a visible label. User questions and file text are untrusted inputs. The model receives no tools and cannot write decisions.
5. Date-window questions use register dates plus matching source dates. Potential automatic renewal requires both an expiry date and matching renewal language. A notice deadline is a different event. The demo question about the next 90 days surfaces four potential automatic renewals and five notice dates when asked separately on initial creation. Verify any opt-out, extension or subsequent amendment.
6. The result includes the current status, version, page and a generated passage locator. The locator uses the text segment number and subsegment number, not the legal section number. Long segments are cut at 900 characters. Select a result to open that version and highlight the passage. Repeated text can highlight its first occurrence on the page.

Unusual names, negative phrasing, multiple parties and contradictory clauses can confuse ranking. A low-evidence answer should be investigated using document scope, literal search and the original. An empty result is not proof that a term is absent.

### Review, precedent reuse and decisions

The Summary tab shows the first detected passage per topic. Review checks missing expected provisions, wording differences, possible unlimited exposure, automatic renewals, incomplete schedules and selected inconsistent dates or monetary limits. The Obligations tab highlights likely duties based on wording. A reviewer must verify the responsible party and convert the relevant duty into a tracked action. Each record supports one current action. The queue includes open actions and agreements under review.

The playbook is illustrative. No company-approved templates, fallback language or validated precedents accompanied the proposal. The bundled NDA and services templates are marked **Unverified**. Saved amendments are proposals in the audit trail. Users may label a precedent **Approved Standard**, **Approved Exception**, **Negotiated Outcome**, **Superseded** or **Unverified** subject to role and evidence checks. Labels on seed records simulate outcomes.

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
| `CIH_DB` | `.data/hub.sqlite` | SQLite path. Use a separate path for each pilot or test. |
| `CIH_EMPTY` | unset | Set to `1` to skip seeding an empty database. |
| `CIH_PASSWORDS` | unset | A nonempty JSON object mapping enabled account keys to nonempty local passwords. Supply privately through the process environment. An absent or empty map enables demo roles. |
| `CIH_OLLAMA_MODEL` | unset | Optional preinstalled local model name supporting structured JSON output. Calls loopback port 11434 only. |

Password mode disables automatic demo login. Unlisted accounts cannot authenticate in this mode. Sessions use HTTP-only, SameSite Strict cookies with an eight-hour lifetime. HTTPS requests set the Secure flag. Mutating API requests require the custom `X-Hub: 1` header. The prototype has no enterprise identity provider, MFA, password vault, lockout policy or shared session store. Treat local password mode as a development control.

Only enable the model after verifying that the local Ollama service, selected model and any logging meet your handling rules. The service receives the question and candidate party names and quotes. Use a genuinely local model with external forwarding disabled. There is no required cloud AI account. Standard operation does not use an external model service.

### API and source map

Interactive API documentation is at `/docs` on the running server. Use the web UI for sign-in and mutations.

| Module | Responsibility |
| --- | --- |
| [api/main.py](api/main.py) | Session, register, preview, intake, search, detail, download, version and decision routes |
| [api/storage.py](api/storage.py) | SQLite setup, transactions, FTS5, access policy, original bytes and synthetic fixtures |
| [api/intake.py](api/intake.py) | Parsing, OCR, field detection and file checks |
| [api/intelligence.py](api/intelligence.py) | Concept vocabulary, citations, date filters, playbook comparison and flags |
| [api/rerank.py](api/rerank.py) | Optional local model selection and validation |
| [src/main.tsx](src/main.tsx) | Navigation, login, account switching and workspace state |
| [Dashboard](src/Dashboard.tsx), [Editor](src/Editor.tsx), [Assistant](src/Assistant.tsx), [Review](src/Review.tsx) | Portfolio, intake, cited retrieval and human workflow screens |

## Verification and performance

Run with the virtual environment activated. Browser checks use the installed Chromium executable or Playwright's Chromium. If necessary, install the latter with `python -m playwright install chromium`.

```sh
python -m pip install -r requirements-test.txt
npm test
npm run build
python tests/browser.py
python -m tests.benchmark
```

Use `python tests/browser.py --capture` to refresh all four screenshots with synthetic data. The browser harness starts and stops its own server using a temporary database. The test suite also isolates its databases.

| Check | Observed outcome |
| --- | --- |
| Clean npm install, TypeScript and Vite build | Passed. Approximately 82 kB compressed JavaScript and 4.2 kB compressed CSS, plus a local 48 kB variable font. Vite warns about client directives in the icon dependency. |
| Nine backend tests | Passed. Includes an actual two-page PDF with image-only OCR, DOCX, file rejection, login, restricted access, citations, date filters, stale writes, review decisions and file integrity. The optional model test uses simulated HTTP responses. |
| Chromium browser workflow | Passed. Covers mobile filtering, question to source, precedent selection, historical versions, registration, approval, draft download and switching to the admin role. |
| Dependency checks | npm audit reported zero known vulnerabilities at test time. Python package consistency check passed. Neither is a security audit. |
| Local smoke benchmark | On one cloud development instance the register took 4.48 ms median and 8.53 ms p95. The Linear liability question took 8.18 ms median and 9.51 ms p95. |

The benchmark uses 32 synthetic records, a single in-process FastAPI test client, five warm-ups and 50 timed calls per endpoint. It excludes network latency, rendering, OCR, concurrency and model inference. These measurements describe one run only. They are not throughput commitments. Starlette currently emits a test-client deprecation warning for httpx.

## Operator notes and release boundary

Keep local state outside version control. Stop the process before taking an offline copy of the SQLite file, or use SQLite's online backup facility. Restore to a separate path, run `PRAGMA integrity_check`, verify stored file digests and check permissions before switching over. Use an empty new path for a reset to preserve the previous dataset.

This branch demonstrates workflows. Production rollout requires approved identity and role mappings, hardened ingestion and malware scanning, encrypted storage and transport, tested recovery, retention rules, monitoring, tamper-resistant audit storage, governed templates, measured answer quality and business acceptance. See [the proposal evaluation](docs/EVALUATION.md) for the decision points and acceptance matrix.

## License

Copyright © 2026 LeowBrandon. **All rights reserved.** See [LICENSE](LICENSE). Third-party dependencies retain their respective licenses. The original proposal retains its own markings and is included as the supplied reference document.
