"""Extractive retrieval over a pre-authorized corpus, with transparent concept vectors."""

import math
import re
from .rerank import select_passages
from datetime import date, timedelta

# Illustrative rules and language, never treated as actual corporate policy.
BOOK = {
    "Scope": (
        "scope deliverables deliver work services",
        "The parties will confirm scope and deliverables in writing.",
    ),
    "Payment": (
        "payment payments invoicing bill pay payable invoice invoices fees pricing price cost compensation billing",
        "Invoices are payable within 30 days.",
    ),
    "Term": (
        "term duration expiry expire expires expiration effective commencement",
        "The term ends on the stated expiry date.",
    ),
    "Renewal": (
        "renewal renewals renew renews renewed extension rollover notice",
        "Renewal requires written mutual consent.",
    ),
    "Termination": (
        "termination terminated terminate cancel cancellation exit ending breach",
        "Either party may terminate on 30 days written notice.",
    ),
    "Confidentiality": (
        "confidentiality confidential secrecy disclose disclosure nda",
        "Confidential information must be protected for three years.",
    ),
    "Data protection": (
        "privacy personal gdpr pdpa protection processing",
        "Personal data must be processed only on documented instructions.",
    ),
    "IP": (
        "ownership copyright intellectual property ip inventions",
        "Each party retains its background intellectual property.",
    ),
    "Warranty": (
        "warranty warranties warrants",
        "Services must conform to the agreed specifications.",
    ),
    "Indemnity": (
        "indemnity indemnifies indemnification indemnify indemnities harmless",
        "Indemnity is limited to third-party claims.",
    ),
    "Liability": (
        "liability liabilities damages cap capped exposure uncapped losses",
        "Liability is capped at fees paid in the preceding 12 months.",
    ),
    "Governing law": (
        "jurisdiction governing law laws govern court venue dispute",
        "The laws of Malaysia govern this agreement.",
    ),
    "Service levels": (
        "sla uptime availability service-level downtime",
        "Monthly uptime must reach 99.9%.",
    ),
    "Audit": (
        "audit inspection inspect records",
        "Audit rights require reasonable written notice.",
    ),
}
STOP = set(
    [
        "who",
        "what",
        "is",
        "when",
        "how",
        "which",
        "where",
        "can",
        "are",
        "will",
        "would",
        "shall",
        "must",
        "may",
        "do",
        "does",
        "did",
        "for",
        "with",
        "a",
        "of",
        "to",
        "in",
        "was",
        "were",
        "has",
        "have",
        "be",
        "and",
        "or",
        "on",
        "under",
        "that",
        "their",
        "there",
        "this",
        "these",
        "our",
        "the",
        "us",
        "all",
        "show",
        "list",
        "tell",
        "me",
        "about",
        "contract",
        "contracts",
        "agreements",
        "agreement",
        "agreed",
        "next",
        "active",
        "days",
        "day",
        "within",
        "any",
        "my",
        "please",
        "company",
        "by",
        "from",
        "i",
        "it",
        "terms",
        "clause",
        "clauses",
    ]
)


def tokens(text):
    return set(re.findall(r"[a-z0-9]+(?:-[a-z]+)?", text.lower())) - STOP


def topics(words):
    return [
        t for t, (aliases, _) in BOOK.items() if words.intersection(aliases.split())
    ]


def vector(words):
    weights = {k: 1 for k in words}
    weights.update({"@" + t: 1.6 for t in topics(words)})
    return weights


def similarity(a, b):
    return sum(v * b.get(k, 0) for k, v in a.items()) / math.sqrt(
        max(1, sum(x * x for x in a.values()) * sum(x * x for x in b.values()))
    )


def passages(pages):
    for i, page in enumerate(pages, 1):
        for j, part in enumerate(
            re.split(r"\n+|(?<!\d\.)(?<=[.!?])\s+(?=[A-Z])", page["text"]), 1
        ):
            for k in range(0, len(part), 900):
                quote = part[k : k + 900].strip()
                if quote:
                    yield dict(page=i, section=f"{j}.{k // 900 + 1}", quote=quote)


def analyze(chunks, kind, book=None):
    required = (
        ["Confidentiality", "Term", "Governing law"]
        if kind == "NDA"
        else ["Payment", "Termination", "Liability", "Governing law"]
    )
    clauses = []
    obligations = []
    flags = []
    seen = set()
    caps = set()
    dates = set()
    for p in chunks:
        q = p["quote"]
        if re.fullmatch(r"\d+[.)] [A-Za-z ]{1,26}", q) and len(q.split()) <= 4:
            continue
        if re.search(
            r"\b(must|shall|will|payable|required to|responsible for|agrees? to|undertakes? to|(?:are|is) due)\b",
            q,
            re.IGNORECASE,
        ) and not re.search(r"\b(?:will|shall) (?:not )?be liable\b", q, re.I):
            obligations.append(p)
        if re.search("expiry date|end date", q, re.IGNORECASE):
            dates.update(re.findall(r"\d{4}-\d\d-\d\d", q))
        for t in topics(tokens(q)):
            if t == "Payment" and q.lower().startswith("liability"):
                continue
            seen.add(t)
            same = (book[t] if book else BOOK[t][1]).casefold() in q.casefold()
            clauses.append(dict(**p, topic=t, match=same))
            if t == "Liability":
                caps.update(
                    re.findall(
                        r"(?:USD|MYR|RM|\$)\s*[\d,]+|unlimited|uncapped",
                        q,
                        re.IGNORECASE,
                    )
                )
            if not same and t in required and not any(f["topic"] == t for f in flags):
                flags.append(
                    dict(
                        **p,
                        topic=t,
                        reason="Wording differs from the sample position. Verify scope and exceptions.",
                    )
                )
        for pattern, topic, reason in [
            (
                r"uncapped|unlimited liability|liability is unlimited",
                "Liability",
                "Potential uncapped exposure. Confirm limits and carve-outs.",
            ),
            (
                r"auto(?:matic(?:ally)?)?[- ]renew|renew\w* automatically",
                "Renewal",
                "Automatic renewal. Check opt-out notice and assign a reminder.",
            ),
            (
                r"(?:schedule|appendix).*?(?:TBD|to follow|missing)|\[insert",
                "Scope",
                "Possible incomplete schedule. Obtain the missing details.",
            ),
        ]:
            if re.search(pattern, q, re.IGNORECASE):
                flags.insert(0, dict(**p, topic=topic, reason=reason))
    for t in required:
        if t not in seen:
            flags.append(
                dict(
                    topic=t,
                    reason="No matching wording found. Check the complete original before proposing text.",
                )
            )
    for topic, values in [("Liability", caps), ("Term", dates)]:
        if len(values) > 1:
            flags.insert(
                0,
                dict(
                    topic=topic,
                    reason="Potential conflict. Check these references together: "
                    + ", ".join(sorted(values)),
                ),
            )
    summary = {}
    for item in clauses:
        summary.setdefault(item["topic"], item)
    return dict(
        clauses=clauses,
        obligations=obligations,
        flags=flags,
        summary=list(summary.values()),
    )


def answer(question, corpus):
    """corpus contains only current versions visible to the requester."""
    words = tokens(question)
    query = vector(words)
    ranked = []
    window = re.search(r"next (\d{1,3}) days?", question, re.IGNORECASE)
    renewal = "Renewal" in topics(words)
    notice = bool(words & {"notice", "notices"})
    if (
        window
        and not renewal
        and not words.intersection(
            {"expiry", "expiration", "expire", "expires", "expiring"}
        )
    ):
        corpus = []
    if window:
        today = date.today().isoformat()
        until = (date.today() + timedelta(days=int(window[1]))).isoformat()
    named = [
        c["party"]
        for c, _ in corpus
        if re.search(r"\b" + re.escape(c["party"]) + r"\b", question, re.I)
    ]
    target = max(named, key=len, default="")
    # Only match names within the authorized corpus. Unknown and inaccessible
    # parties get the same response, without a global name lookup.
    requested = re.search(
        r"\b(?:with|for)\s+([A-Z][\w&.-]*(?: [A-Z][\w&.-]*)*)", question
    )
    if requested and not target and not topics(tokens(requested[1])):
        corpus = []
    query_topics = set(topics(words))
    for c, chunks in corpus:
        if target and c["party"] != target:
            continue
        if (
            re.search(r"\bactive\b", question, re.IGNORECASE)
            and c["status"] != "Signed/Active"
        ):
            continue
        if window:
            key = "notice" if notice else "end"
            if renewal and not notice:
                evidence = next(
                    (
                        p
                        for p in chunks
                        if re.search(
                            r"auto(?:matic(?:ally)?)?[- ]renew|renew\w* automatically",
                            p["quote"],
                            re.I,
                        )
                    ),
                    None,
                )
                if not evidence:
                    continue
            if not today <= c[key] <= until:
                continue
        best = None
        for p in chunks:
            q = p["quote"]
            if window and c[key] not in q:
                continue
            if (
                not window
                and query_topics
                and not query_topics.intersection(topics(tokens(q)))
            ):
                continue
            if re.fullmatch(r"\d+[.)] [A-Za-z ]+", q) or len(q.split()) == 1:
                continue
            hits = similarity(query, vector(tokens(q)))
            if hits <= 0 and not window:
                continue
            score = (
                hits
                + 0.8 * similarity(query, vector(tokens(c["party"])))
                + 0.3 * (question.lower() in q.lower())
            )
            item = dict(
                **p,
                id=c["id"],
                version=c["version"],
                title=c["title"],
                party=c["party"],
                status=c["status"],
            )
            if window:
                if not best or score > best[0]:
                    best = (score, item)
            elif score > 0.14:
                ranked.append((score, item))
        if best:
            if renewal and not notice:
                best[1]["related"] = evidence
            ranked.append(best)
    ranked.sort(key=lambda x: -x[0])
    if ranked and not window:
        ranked = [r for r in ranked if r[0] >= ranked[0][0] * 0.62][:8]
    results = [r[1] for r in ranked]
    engine = "Date filter" if window else "Local matching"
    if not window:
        results, engine = select_passages(question, results)
    if not results:
        summary = "Insufficient evidence in the accessible sources. Check the original records or refine your question."
    elif window:
        summary = (
            f"{len(results)} source-backed "
            + (
                "renewal notice"
                if notice
                else "potential automatic renewal at expiry"
                if renewal
                else "expiry"
            )
            + f" date(s) in the next {window[1]} days. Confirm the terms before acting."
        )
    else:
        summary = "Closest source passage: “" + results[0]["quote"] + "”"
        if len(results) > 1:
            summary += " Multiple passages may differ. Compare the sources before relying on them."
    return dict(summary=summary, results=results, engine=engine)
