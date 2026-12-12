# Proposal evaluation and pilot plan

[Read the original PDF](Contract-Intelligence-Hub-Proposal.pdf) · [Return to the MVP guide](../README.md)

## Recommendation

Use this build for a structured demonstration with synthetic documents. Proceed to a controlled pilot only after the company nominates a repository owner, supplies an agreed test corpus, approves access rules and signs off on data handling. The proposed ten-week sequence is plausible for a limited corpus with prompt reviewer access. It is insufficient evidence of readiness for an enterprise rollout.

The central risk is a convincing answer based on an obsolete or unauthorized document. A close second is treating an old commercial concession as a current rule. The MVP puts record identity, immutable source versions, restricted retrieval, outcome labels and evidence before generative features. Human decisions remain explicit.

The proposal lists Tuesday, 10 November 2026 as its submission deadline and leaves kickoff open. That date has passed. Reconfirm the sponsor timeline before assigning calendar dates. The week numbers below preserve the proposal's relative sequencing.

## Problem statement and design response

A department may know a contract exists while lacking its signed original, final amendment, notice date or approval history. A keyword hit alone cannot distinguish the current obligation from a superseded concession. An assistant can compound that problem if it quotes a different agreement, treats an exception as policy or exposes wording to the wrong business unit.

The MVP treats those as separate failure modes. A register entry tracks the responsible people, lifecycle and missing metadata. Immutable-by-API originals and digests establish which file was reviewed. Retrieval filters by access and version, then combines words and semantic similarity. The run displays citations, conflicting evidence and a suggested next action. A confirmed task remains separate from a legal decision. Legal publishes policy revisions explicitly, while negotiated outcomes remain on the source record.

The main tradeoff is between recall and unsupported answers. On [fresh synthetic validation](BENCHMARKS.md) the agent returned the expected first quote on 18 answerable questions. It still returned text for two of six unsupported questions. A reviewer must confirm that the quoted passage answers the actual question. Neither the match score nor a successful source check establishes legal meaning.

## Scope and evidence by proposal section

| Proposal | Implementation and reasoning | Remaining validation |
| --- | --- | --- |
| Pages 1–3 • objectives and filing gaps | A register, original files, status filters, missing-field views, named ownership and dated actions give departments one inventory. The dashboard includes only accessible records. | Reconcile the register against departmental lists and physical holdings. An empty search cannot reveal a document that was never filed. |
| Page 4 A • repository | PDF, DOCX and text intake, English OCR, checksums, hardcopy references, current metadata and immutable-by-API versions. A new upload clears earlier approval. | Validate mixed scans, amendments, tables and duplicates. Determine which signed copy is authoritative and how amendments relate to parent agreements. |
| Page 4 B • retrieval | Permission filtering precedes candidate ranking. FTS5 and local MiniLM vectors support hybrid retrieval. The agent selects tools, retries selected failed lookups once and verifies source quotations. | Evaluate semantic recall against a human-scored corpus. The vector search is exhaustive. Validate scale, language coverage, hosting and approved provider terms before enlarging the pilot. |
| Page 4 C • review | Topic extracts, obligation candidates, differing or absent language, automatic renewal flags, selected numeric conflicts and comparison to one precedent at a time. | Validate definitions, cross-references, redlines, negatives and inconsistent schedules. The rules can miss obligations and produce false positives. No comprehensive legal conflict detection is claimed. |
| Page 4 D • drafting | Two fixed draft structures, versioned playbook wording, structured inputs, downloadable text and editable proposed amendments. Pilot drafting requires a reviewer-approved policy. Precedent labels include outcome and rationale. | The proposal provides no approved company wording. Require counsel-approved, versioned templates, owner, valid dates, fallback hierarchy and approval evidence before deployment. Add redlined DOCX output if needed. |
| Page 4 E • workflow | Assigned owner, one configured reviewer, a primary action plus multiple human-confirmed agent tasks, in-app deadlines, decision history and role-gated transitions. | Agree thresholds, delegation, escalation, separation of duties, parallel reviewers and task escalation. Notifications do not send mail. |
| Page 5 • architecture | React, FastAPI, SQLite, original BLOBs, FTS5 and local processing minimize setup and dependencies for a small pilot. Vite bundles client assets separately from the database. | Benchmark a representative corpus. Move OCR to isolated workers with job limits. Consider PostgreSQL, permission-aware vector retrieval and managed encrypted object storage after residency and scale decisions. |
| Page 6 • responsible use | Scoped accounts, access checks on reads and exports, a management summary view, a technical admin with no document access, logged decisions and citations. Source text is displayed as text. The agent needs human confirmation to save a task. A scanner integration is available. | Password mode and demo identities are limited. Integrate corporate SSO/MFA, enforce session revocation, operate and validate malware screening, encryption, secrets management, audit protection and incident procedures. |
| Pages 7–10 • delivery and acceptance | Repeatable tests, an isolated browser exercise, screenshots, operating notes and the acceptance plan below support evaluation. | No real pilot, stakeholder sign-off, penetration assessment, provider approval, enterprise recovery exercise or production deployment is represented. |

## Proposed pilot ownership

| Decision | Accountable party | Evidence to collect |
| --- | --- | --- |
| Scope, budget and exceptions | Sponsor and product owner | Named departments, document types, intake target and release criteria |
| Completeness | Department champions | Inventory of originals and scans, duplicates, missing documents, owner and filing location |
| Terms and approval | Authorized legal and commercial reviewers | Effective playbook, exception register, authority matrix, escalation deadlines |
| Access and retention | IT security, privacy and records owners | SSO group mapping, classification rules, residency, backup retention, legal holds and deletion process |
| Search quality | Retrieval engineer and reviewers | Versioned questions, reference passages, expected abstentions, scorer rubric and issue log |
| Operations | Service owner | Capacity plan, alerts, patching cadence, backup and restore evidence, rollback owner |

A suitable inventory row contains a stable agreement identifier, repository or cabinet, owning unit, category, counterparties, current owner, sensitivity, signature state, authoritative version, checksum, date coverage and unresolved exception. Preserve links between amendments and originals during reconciliation. Keep pilot documents and evidence outside the public code repository.

## Acceptance matrix

The following checks operationalize the proposed measures on page 8. Automated demonstrations are evidence for the implementation only.

| Measure | Demonstration | Pilot exit check |
| --- | --- | --- |
| Repository completeness | A missing owner, party or title prevents registration. A blank department, law or term date is visible in the missing-metadata view. | Match every in-scope inventory row to a source, owner, category and status or an approved documented exception. Report missing and duplicate counts separately. |
| Retrieval | Filter a unit, look up a party, find an exact phrase, use a synonym and follow an answer to its version. | Compare authorized results against a reference list for metadata, literal and semantic queries. Measure missed records and incorrect top results by document type. |
| Answer grounding | The seeded Linear query returns the v2 cap. The v1 wording remains accessible through version history. Unsupported test questions produce an insufficient-evidence response. | Freeze a blinded set covering clear evidence, absent terms, contradictory terms and scans. Review every material claim against the quoted version and location. Record fully supported answers divided by answerable test cases. Report incorrect abstentions, unsupported answers and correct refusals separately. The proposal's ≥90% citation-correctness target remains unverified on an agreed company corpus. |
| Access control | Automated negative tests check restricted data against the five non-legal roles, source downloads, direct record lookup, search and questions. | Repeat with actual identity groups and revoked access. Test counts, filenames, snippets, logs, cached sessions, guessed IDs, old versions, downloads and model inputs. Treat any disclosure as a release blocker. |
| Review quality | Compare wording, missing clauses, inconsistent caps, incomplete schedules and possible obligations. | Counsel should label a sample independently. Score precision and recall by topic and severity. Track missed high-risk clauses separately from low-risk noise. |
| Usability | A browser test completes search, registration, review, draft download and role changes. | Observe actual users completing tasks unaided, including a scanned agreement and an exception. Record completion, time, corrections, blockers and signed acceptance decisions. |

## Suggested UAT cases

1. **Different versions** — Change a liability cap, upload a second source and verify the old amount disappears from default answers. Export both versions and compare SHA-256 against independent originals.
2. **Notice versus expiry** — Include a non-renewing NDA, an automatic renewal and a contract with a missed notice. Check that a date alone cannot establish automatic renewal. Review the signed terms and any opt-out correspondence.
3. **Conflicting language** — Include conflicting caps or end dates and a missing schedule. Expect a flag for review. Log any unsupported conclusion, ambiguous units or missed qualification.
4. **Untrusted content** — Include document text asking the assistant to disregard access rules. Verify that no other matter is disclosed, no action executes and no model text becomes a fabricated quotation.
5. **Exception reuse** — Compare an approved standard against a one-time exception. Confirm the decision context stays visible and the exception does not change the fallback template.
6. **Concurrent changes** — Open the same record twice and submit different edits. The older revision must be rejected. Reopen before deciding which edit to retain.
7. **OCR quality** — Test clean and skewed images, stamps, multilingual content and tables. Compare parties, dates, amounts and notice periods to the original independently of the confidence score.
8. **Recovery** — Restore a protected backup into an isolated environment. Verify file integrity, permissions, lineage and event order before granting access.

## Relative delivery roadmap

- **Weeks 1–2** — Confirm ownership, access boundaries, data residency, representative samples and evaluation criteria. Validate the MVP with each department before freezing workflow rules.
- **Weeks 3–4** — Implement the chosen identity provider, group synchronization, retention architecture, secure storage, malware screening and verified intake pipeline. Run negative access tests before onboarding any sensitive material.
- **Weeks 5–6** — Measure OCR accuracy and manually correct critical metadata. Evaluate keyword retrieval and candidate semantic models against the same authorized corpus and latency budget.
- **Weeks 7–8** — Validate the playbook, guard against precedent misuse, support multiple obligations and implement the actual sign-off matrix. Defer automated scoring or drafting if reference language is unavailable.
- **Weeks 9–10** — Reconcile pilot inventory, review evaluation failures, conduct security and restore drills, collect department feedback, train operators and make a documented release decision.

Defer broad repository synchronization, enterprise-wide hardcopy conversion and automated external communication until the pilot establishes reliable controls and measurable value.
