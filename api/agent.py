"""A bounded, read-only agent. Proposed tasks cross a separate human confirmation gate."""

import math
import re
from functools import lru_cache
from datetime import date, timedelta
from time import perf_counter
import numpy as np
from . import semantic
from .storage import chunks, candidates, visible
from .intelligence import analyze, answer, tokens, topics

# Descriptions are embedded once. The closest task selects the next tool when the
# user has not supplied an explicit operation. No document can issue commands.
TOOLS = {
    "review": [
        "check unusual legal risks against standard wording",
        "identify contract red flags and deviations from policy",
        "assess problematic conditions and missing clauses",
    ],
    "obligations": [
        "what responsibilities must each party fulfil",
        "extract duties, obligations and required actions",
        "what needs to be done by the parties",
    ],
    "compare": [
        "show changes between revisions",
        "compare the last two versions",
        "how did the latest amendment change the contract",
    ],
    "summary": [
        "give an executive overview of key provisions",
        "summarise the terms of this document",
        "brief me on this deal",
    ],
    "lookup": [
        "answer a question about specific contract terms",
        "find a specific provision or contractual amount",
        "how much does a party owe",
    ],
}


@lru_cache(maxsize=1)
def routes():
    return semantic.encode([s for texts in TOOLS.values() for s in texts])


def route(question, embedding):
    q = question.casefold()
    if re.search(
        r"\b(approve|sign|email|send|delete|execute|accept|reject)\b", q
    ) and not re.match(r"^(who|what|when|does|did|must|how)\b", q):
        return "blocked"
    if re.search(r"next \d{1,3} days?", q):
        return "calendar"
    if re.search(r"\b(versions?|revisions?|changed|redline)\b", q):
        return "compare"
    if re.search(r"\b(risks?|red flags?|deviations?|playbook|non.standard)\b", q):
        return "review"
    if re.search(r"\b(obligations|responsibilities|duties)\b", q):
        return "obligations"
    if re.search(r"\b(summary|summari[zs]e|overview)\b", q):
        return "summary"
    # Short factual questions can resemble the summary prompt. Prefer narrow
    # evidence unless the user asks for the whole document.
    if topics(tokens(q)) or re.match(r"^(who|whose|where|when|which)\b", q):
        return "lookup"
    scores = (routes() @ embedding).reshape(len(TOOLS), -1).max(axis=1)
    choice = list(TOOLS)[int(np.argmax(scores))]
    return (
        choice
        if max(scores) > (0.40 if choice == "obligations" else 0.53)
        else "lookup"
    )


def cite(c, p, v=None):
    return {
        **p,
        **{k: c[k] for k in ("id", "title", "party", "status")},
        "version": v or c["version"],
    }


def scope(question, records):
    names = sorted({r["party"] for r in records}, key=len, reverse=True)
    for name in names:
        match = re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", question, re.I)
        if match:
            return [r for r in records if r["party"] == name], (
                question[: match.start()] + " " + question[match.end() :]
            ).strip()
    if re.search(r"\b(?:with|for)\s+[A-Z][a-zA-Z]+", question):
        return [], question
    return records, question


# Only one bounded reformulation is permitted, only if the first search
# abstains. These common legal variants change retrieval, never a quotation.
VARIANTS = [
    (r"\bsubleas(?:e|ing|ed)\b", "subletting"),
    (r"\binsurance\b", "insure"),
    (r"\bremuneration\b", "payment"),
    (r"\bcancellation\b", "termination"),
    (r"\bauthori[sz]ation\b", "permission"),
    (r"\bconfidentiality\b", "non-disclosure"),
    (r"\bintellectual property\b", "IP"),
    (r"\bexpiry\b", "expiration"),
    (r"\breimburse(?:ment)?\b", "repay"),
    (r"\bassignability\b", "transfer"),
]


def alternate(q):
    for pattern, replacement in VARIANTS:
        if re.search(pattern, q, re.I):
            return re.sub(pattern, replacement, q, flags=re.I)
    return q


MONEY = re.compile(
    r"(?:[€£$¥]|\b(?:RM|MYR|USD|EUR|GBP|SGD|HKD|AUD|INR|CAD))\s*[0-9]|[0-9]\s*(?:USD|EUR|MYR|dollars?|ringgit|pounds?)\b",
    re.I,
)


def lookup(db, records, q, encoded, log):
    lexical = candidates(db, records, q, False)
    keys = {(c["id"], p["page"], p["section"]) for c, parts in lexical for p in parts}
    log("Full-text search", f"{len(keys)} candidate passages")
    hits = semantic.search(db, records, encoded)
    log("Semantic search", f"{len(hits)} accessible passages · MiniLM")
    mapping = {c["id"]: c for c in records}
    words = tokens(q)
    concepts = set(topics(words))
    if re.search(r"\bend (?:the |this )?(?:deal|contract|agreement)", q, re.I):
        concepts.add("Termination")
    qualifiers = words & {
        "signatory",
        "signed",
        "signatories",
        "penalty",
        "penalties",
        "late",
        "bank",
        "arbitration",
        "interest",
        "insurance",
        "shipping",
        "tax",
        "taxes",
        "exclusions",
        "discount",
        "rebate",
        "address",
        "currency",
    }
    monetary = bool(
        re.search(
            r"\b(amount|monetary value|contract value|total cost|price in|how much (?:money|rent))\b",
            q,
            re.I,
        )
    )
    if monetary:
        log("Check units", "Require currency and amount in source")
    ranked = []
    for p in hits:
        text = p["quote"]
        if len(text.split()) < 3 or re.fullmatch(r"\d+[.)] [A-Za-z ]{1,28}", text):
            continue
        if monetary and not MONEY.search(text):
            continue
        terms = tokens(text)
        if qualifiers and not qualifiers.intersection(terms):
            continue
        match = bool(concepts.intersection(topics(terms)))
        lexical_hit = (p["id"], p["page"], p["section"]) in keys
        cosine = p.pop("semantic")
        if cosine < (0.24 if match else 0.41):
            continue
        if concepts and not match and cosine < 0.49:
            continue
        score = (
            0.76 * cosine
            + 0.14 * match
            + 0.06 * lexical_hit
            + 0.04 * min(len(words & terms), 2) / 2
        )
        ranked.append((score, cite(mapping[p["id"]], p)))
    ranked.sort(key=lambda x: -x[0])
    if not ranked:
        return [], 0
    top = ranked[0][0]
    gap = top - ranked[1][0] if len(ranked) > 1 else 0.2
    confidence = round(
        min(0.98, max(0.01, 1 / (1 + math.exp(-11 * (top + 0.45 * gap - 0.36))))), 3
    )
    if confidence < 0.55:
        return [], confidence
    return [p for score, p in ranked[:5] if score >= top - 0.10], confidence


def execute(db, user, question, record_id="", book=None):
    start = perf_counter()
    trace = []

    def log(tool, detail):
        trace.append(
            dict(tool=tool, detail=detail, ms=round((perf_counter() - start) * 1000, 1))
        )

    rows = [c for c in visible(db, user) if not record_id or c["id"] == record_id]
    selected, q = scope(question, rows)
    log("Check access", f"Records in scope · {len(selected)}")
    encoded = semantic.encode([q])[0]
    goal = route(q, encoded)
    log("Plan", goal.capitalize())
    result = dict(
        goal=goal,
        trace=trace,
        results=[],
        summary="",
        confidence=None,
        state="answered",
        proposal=None,
    )

    def stop(reason, state="abstained"):
        log("Stop", reason)
        result.update(summary=reason, state=state, results=[], proposal=None)
        return result

    if goal == "blocked":
        return stop(
            "I cannot approve, sign or send agreements. Use the human review workflow.",
            "blocked",
        )
    if not selected:
        return stop(
            "Insufficient evidence in the accessible sources. Select an agreement or check the name."
        )
    if goal not in ("lookup", "calendar") and len(selected) != 1:
        return stop("Select one agreement so I can check the correct source version.")
    c = selected[0]
    proposal = ""
    sources = []
    if goal == "lookup":
        if re.search(r"\bactive\b", q, re.I):
            selected = [x for x in selected if x["status"] == "Signed/Active"]
        sources, score = lookup(db, selected, q, encoded, log)
        if not sources and (rewrite := alternate(q)) != q:
            log("Retry", "One alternate legal term")
            sources, score = lookup(
                db, selected, rewrite, semantic.encode([rewrite])[0], log
            )
            score = min(score, 0.8)
        result["confidence"] = score
        if not sources:
            return stop(
                "Insufficient evidence. Try an exact phrase or select another agreement."
            )
        c = next(x for x in selected if x["id"] == sources[0]["id"])
        summary = "“" + sources[0]["quote"] + "”"
        if len({p["id"] for p in sources}) > 1:
            summary = "Multiple agreements match. Select one to resolve the question."
            result.update(state="ambiguous", confidence=None)
        elif set(topics(tokens(q))) & {"Liability", "Term", "Payment"}:
            # Re-open the full document when amounts or dates need a second check.
            analysis = analyze(chunks(db, c), c["kind"])
            log("Check conflicts", "Reviewed surrounding provisions")
            for topic in ["Liability", "Term", "Payment"]:
                if topic not in topics(tokens(q)):
                    continue
                related = [x for x in analysis["clauses"] if x["topic"] == topic]
                pattern = {
                    "Term": r"\d{4}-\d\d-\d\d",
                    "Payment": r"\d+ days?",
                    "Liability": r"(?:MYR|RM|USD|\$|EUR|GBP)\s*[\d,]+|unlimited|uncapped",
                }[topic]
                if topic == "Term":
                    related = [
                        x
                        for x in related
                        if re.search("expiry|expiration|end date", x["quote"], re.I)
                    ]
                mentions = [
                    (x, m)
                    for x in related
                    if (m := re.search(pattern, x["quote"], re.I))
                ]
                if len({m[0].casefold() for x, m in mentions}) > 1:
                    sources = [cite(c, x) for x, m in mentions][:10]
                    result.update(state="conflict", confidence=None)
                    summary = (
                        "Potential conflict in "
                        + topic.lower()
                        + " provisions. Review all cited wording before deciding."
                    )
                    proposal = "Resolve conflicting " + topic.lower() + " terms"
                    break
        if result["state"] == "answered":
            proposal = "Verify the cited provision with the business owner"
    elif goal == "calendar":
        corpus = [(x, chunks(db, x)) for x in selected]
        a = answer(question, corpus)
        sources = a["results"]
        if not sources:
            return stop(a["summary"])
        log("Match deadlines", f"{len(sources)} dated passages")
        summary = a["summary"]
    else:
        parts = chunks(db, c)
        log("Read source", f"{c['party']} · v{c['version']} · {len(parts)} passages")
        if goal == "compare":
            if c["version"] < 2:
                return stop("No earlier source version is available.")
            old = chunks(db, c, c["version"] - 1)
            from collections import Counter

            def changes(before, after):
                remaining = Counter(p["quote"] for p in before)
                for p in after:
                    if remaining[p["quote"]]:
                        remaining[p["quote"]] -= 1
                    else:
                        yield p

            added = list(changes(old, parts))
            removed = list(changes(parts, old))
            log("Compare versions", f"{len(added)} added · {len(removed)} removed")
            summary = f"Version {c['version']} adds {len(added)} passage(s) and removes {len(removed)}. Showing up to ten of each."
            sources = [cite(c, dict(**p, label="Added")) for p in added[:10]] + [
                cite(c, dict(**p, label="Removed"), c["version"] - 1)
                for p in removed[:10]
            ]
            if not sources:
                return stop("No source text differences detected.", "unchanged")
            proposal = "Review changes against v" + str(c["version"] - 1)
        else:
            a = analyze(parts, c["kind"], book)
            if goal == "review":
                findings = a["flags"]
                log("Check playbook", f"{len(findings)} review flags")
                result["findings"] = [
                    dict(
                        topic=f["topic"],
                        reason=f["reason"],
                        fallback=book[f["topic"]] if book else "",
                    )
                    for f in findings[:12]
                ]
                sources = [
                    cite(c, dict(**f, label=f["topic"]))
                    for f in findings
                    if f.get("quote")
                ][:12]
                if not sources:
                    sources = [cite(c, p) for p in a["summary"][:3]]
                summary = f"{len(findings)} potential issues to verify. Missing terms are detection gaps, not proof of omission."
                if findings:
                    proposal = (
                        "Check "
                        + findings[0]["topic"].lower()
                        + " wording and document the outcome"
                    )
            else:
                items = a[goal]
                log("Extract " + goal, f"{len(items)} passages")
                summary = f"{len(items)} {'potential obligations' if goal == 'obligations' else 'key provisions'} found. Showing up to 12."
                sources = [
                    cite(c, dict(**p, label=p.get("topic", "Potential duty")))
                    for p in items[:12]
                ]
                if goal == "obligations":
                    proposal = "Confirm the responsible parties and due dates"
    if not sources:
        return stop("No supporting passages detected. Check the original manually.")
    verified = []

    def verified_quote(hit):
        source = db.execute(
            "SELECT quote FROM chunks WHERE id=? AND version=? AND page=? AND section=?",
            (hit["id"], hit["version"], hit["page"], hit["section"]),
        ).fetchone()
        return source and source[0] == hit["quote"]

    for hit in sources:
        if not verified_quote(hit) or (
            hit.get("related") and not verified_quote({**hit, **hit["related"]})
        ):
            return stop("Source verification failed. Reopen the record.")
        verified.append(hit)
    log("Verify citations", f"{len(verified)} source matches")
    result.update(summary=summary, results=verified)
    if (
        proposal
        and user in ["owner", "legal"]
        and c["status"] not in ["Archived", "Superseded", "Terminated", "Expired"]
    ):
        hit = verified[0]
        result["proposal"] = dict(
            record=c["id"],
            rev=c["rev"],
            version=hit["version"],
            title=proposal,
            owner=c["reviewer"],
            due=str(date.today() + timedelta(days=3)),
            page=hit["page"],
            section=hit["section"],
        )
        log("Propose task", "Waiting for human confirmation")
    return result
