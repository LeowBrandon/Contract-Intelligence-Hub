# Agent quality, confidence and efficiency

[Application guide](../README.md) · [Run the benchmark](../evaluation/run.py) · [First challenge](../evaluation/initial.json) · [Current results](../evaluation/results.json)

## Decision

The agent is useful for finding the next passage to inspect. Keep human review mandatory. On the fresh synthetic validation set the agent made 22 correct decisions out of 24, compared with 18 for the baseline. It retrieved the expected first passage on all 18 answerable cases. On the six unsupported questions it abstained correctly four times. The two misses show why an accurately copied passage can still be an incorrect answer.

The proposal proposes at least 90% citation correctness **on agreed questions**. The observed first-citation rate for answerable validation questions is 18/18. Among all 20 validation responses returning evidence, 18 had a correct first result, or 90%. The approximate 95% Wilson interval for the latter proportion is 70% to 97%. These small, synthetic, author-scored fixtures cannot establish that target on real company agreements. Cases sharing a document are also correlated.

## Design and provenance

All runs use temporary, initially empty SQLite databases. The runner signs in as the synthetic legal reviewer and uploads TXT fixtures through the same HTTP routes used by the interface. One record receives an older version with a different liability cap. The agent runs the actual CPU MiniLM encoder from the pinned package. The baseline uses the keyword and concept approach from the prototype with the optional Ollama reranker disabled. Both paths use the current shared vocabulary. The baseline is an in-tree comparison, not an independently deployed historical release.

The same explicit record ID accompanies a question on both paths. These are within-document retrieval tests. They do not measure cross-portfolio party disambiguation, long-document retrieval or general legal reasoning. The separate authorization and browser tests exercise multiple records and roles.

| Set | Files | Purpose |
| --- | --- | --- |
| Development | [45 cases](../evaluation/cases.py) | Three agreements, 33 positive questions, 12 unsupported questions. Used to develop and refine the agent. |
| Challenge | [24 cases](../evaluation/challenge.py) | Lease and services language, 18 positive questions and six unsupported. Original failure evidence preserved before improving verification and query reformulation. |
| Validation | [24 cases](../evaluation/validation.py) | Logistics and hosting language, 18 positive questions and six unsupported. Authored separately after the changes. The two failures below have been retained. |

The same project author generated and labeled all three sets. None constitutes external validation. A real pilot needs reviewer-blinded examples, an independently managed holdout and a wider distribution of long documents, languages and scans. Do not pool the challenge retest with the original attempt.

## Results by suite

| Suite and engine | Correct decisions | First citation / answerable | Correct abstentions | Precision when returning text | Recall@3 | MRR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Development baseline | 39/45 | 30/33 | 9/12 | 85.7% | 93.9% | 0.9242 |
| Development agent | 45/45 | 33/33 | 12/12 | 100% | 100% | 1.0000 |
| Challenge baseline | 14/24 | 11/18 | 3/6 | 68.8% | 72.2% | 0.6574 |
| Challenge agent, first run | 21/24 | 16/18 | 5/6 | 94.1% | 88.9% | 0.8889 |
| Challenge agent, post-fix retest | 24/24 | 18/18 | 6/6 | 100% | 100% | 1.0000 |
| Validation baseline | 18/24 | 16/18 | 2/6 | 80.0% | 88.9% | 0.8889 |
| Validation agent | 22/24 | 18/18 | 4/6 | 90.0% | 100% | 1.0000 |

- **Correct decision** means returning the labeled passage first for a positive case, or no result for a negative case. Refusing every question would score only the negative cases.
- **First citation accuracy** divides correct first passages by all answerable questions, including any missed questions. **Precision** divides the same count by all questions returning text. **Coverage** counts how often the system returned text. On validation this was 20/24 for each engine.
- **Recall@3** measures the fraction of answerable questions where the single expected passage was among the first three results. **MRR** averages the reciprocal rank of the first correct passage, counting misses as zero.
- **Source integrity** checks document ID, current version, page and exact passage text at the cited location. It was 100% for both paths on returned validation responses. This metric cannot detect a quote that misses the meaning of a question. The system does not evaluate free-form generated legal opinions.

### What changed after the challenge

The first run missed subleasing permission and fire insurance wording. A single bounded retry now tries common legal variants when the first lookup returns insufficient evidence. The first run also returned a three-percent rent increase for a missing monthly rent amount at a match score of 0.897. A monetary check now requires a number and a recognized currency for selected amount questions. This can miss amounts expressed entirely in words or relative caps. The post-fix challenge is a regression result and must not be described as unseen performance.

### Failures on the separate validation set

| Question | What happened | Reviewer implication |
| --- | --- | --- |
| Are customs duties refundable? | The word “duties” selected obligation extraction. The first passage describes a delivery obligation. No lookup confidence was assigned. | A list of responsibilities says nothing about refundable tariffs. Check the tool selected in Run details. |
| How many pallets are shipped? | A per-pallet storage fee was retrieved with a 0.652 score. The document never specifies shipment quantity. | A unit price cannot support a count. The UI warns about a weak match. Require separate evidence for quantity. |

Next validation should add minimum context checks for polysemous terms and answer types, especially rates, quantities, exclusions, dates and currencies. Evaluate those changes against a newly labeled corpus before claiming improvement.

## Confidence and calibration

The code computes passage relevance in [api/agent.py](../api/agent.py). The rank is 0.76 times semantic cosine similarity, plus 0.14 for a shared topic, 0.06 for an FTS5 hit and up to 0.04 for shared tokens. The rank margin is the top score minus the next surviving score, or 0.2 for a sole survivor. The displayed score uses the logistic transform below.

```text
z = 11 × (top + 0.45 × margin − 0.36)
match = clamp(1 / (1 + exp(−z)), 0.01, 0.98)
```

The score is a heuristic, not a fitted probability. Relevance filters run before scoring. No candidates yields zero. A score below 0.55 suppresses the result. An alternate-phrase result is capped at 0.80. Non-lookup tools, ambiguity and conflict have no numeric confidence. This prevents a misleading percentage on a review produced by different rules. The OCR confidence is an independent Tesseract word-confidence average.

| Agent suite | Scored returned responses | Brier score | Expected calibration error |
| --- | ---: | ---: | ---: |
| Development | 33 | 0.0024 | 0.0381 |
| Challenge first run | 17 | 0.0586 | 0.0366 |
| Challenge retest | 18 | 0.0150 | 0.0910 |
| Validation | 19 | 0.0290 | 0.0423 |

Brier score is the mean squared difference between confidence and binary top-result correctness. ECE is the count-weighted mean absolute gap between average confidence and accuracy across five equal-width bins. Lower is better. These are **conditional** on a returned response with a score. They omit abstentions and unscored tool outcomes. In validation two responses in the 0.6–0.8 bin averaged 0.6605 confidence with 50% correctness. Seventeen responses in the top bin averaged 0.9716 with 100% correctness. Two occupied bins give very limited calibration evidence.

## Other checks

- Goal routing matched 14 of 14 development labels covering lookup, review, obligations, comparison, summary and blocked actions. This measures tool selection only. A separate check required both incompatible liability statements and a conflict response.
- Obligation rules identified seven duties and rejected six non-duties on the 13 development sentences, giving precision, recall and F1 of 1.0. This is a small regression set used for development. It includes no expert-labeled long-form obligations.
- The generated single-page image-only scan produced five exact metadata values out of five with mean OCR word confidence 96/100. Extraction took 831.5 ms in the saved run. Actual handwriting, skew, multilingual and low-resolution samples remain unvalidated.
- The integration tests check denied document reads, excluded records in both retrieval paths, source exports, account restrictions, prompt-like text, mandatory policy approval, replay prevention, changed sources, backup verification and restoration. These are targeted tests, not a formal security assessment.

## Performance and efficiency

The runner measured an x86-64 Linux cloud workspace with four CPU equivalents, Python 3.12.14, two ONNX intra-op threads, one API process, CPU-only FP32 inference, SQLite WAL and 384-dimensional float16 storage. Load tests used 99 already-warm requests per configuration, rotating through the 33 positive development questions three times after quality evaluation. The harness uses FastAPI TestClient and either one or four requesting threads. Timing covers the in-process endpoint, retrieval, inference where applicable, audit writes and response handling. Percentiles use nearest rank.

| Engine | Clients | p50 | p95 | p99 | Requests/s |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline | 1 | 8.45 ms | 14.21 ms | 16.79 ms | 110.92 |
| Agent | 1 | 15.07 ms | 22.48 ms | 48.27 ms | 60.72 |
| Baseline | 4 | 26.76 ms | 45.57 ms | 67.38 ms | 138.73 |
| Agent | 4 | 32.65 ms | 51.46 ms | 63.42 ms | 115.55 |

In the single-client sample the agent spent an additional 6.62 ms at the median. It also gained four correct decisions on the 24-case validation suite. The choice of route should reflect the task. Exact phrase search is useful for a known string. The agent adds semantic retrieval and traceable tool execution when the wording is uncertain.

The recorded app startup and login took 914.3 ms after Python imports. Registering the three development records plus one revision took 188.9 ms. Linux process peak RSS was 237,000 KiB (about 231 MiB), including the in-process harness and imported test libraries. This excludes memory used by OCR child processes. No GPU or paid inference endpoint was used. No claims about production throughput, cost savings, energy usage or legal staff time are implied.

Search still performs an exact vector scan over authorized current chunks and filters metadata in application memory. The 512-row scoring batches limit matrix size, but total result processing still scales with corpus size. Repeat measurements with real document lengths, unscoped searches, simultaneous uploads, OCR and browser traffic before setting an SLO. A larger pilot should consider a permission-aware approximate vector index only after comparing recall and isolation against this exact baseline.

## Reproduction

From the repository root with the dependencies in the [README](../README.md) installed, run `python -m evaluation.run`. It overwrites the current JSON report with the new measurements. Regenerate the UI with `npm run build` and run `python tests/browser.py --capture` to refresh the screenshots. The earlier run remains in `initial.json`. The per-case JSON includes expected indices, ranking, first text, source checks, scores and correctness. Corpus hashes identify the exact fixture files. Latency and resource numbers vary by machine.
