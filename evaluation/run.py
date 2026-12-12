"""Reproducible domain evaluation against an isolated API instance. No user files."""

import os, json, hashlib, time, sys, statistics, math, resource, platform, tempfile
from pathlib import Path
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient
from api.main import app
from api.intelligence import analyze, passages
from api.intake import extract, fields
from . import cases, challenge, validation
from .cases import GOALS, LOOKUPS


def rate(num, den):
    return round(num / den, 4) if den else None


def distribution(xs):
    v = sorted(xs)
    return {f"p{p}": round(v[math.ceil(p / 100 * len(v)) - 1], 2) for p in [50, 95, 99]}


def post(client, path, **kw):
    res = client.post("/api/" + path, **kw)
    res.raise_for_status()
    return res.json()


def populate(client, suite=cases):
    ids = {}
    for party, lines in suite.FACTS.items():
        meta = dict(
            title=party + " commercial agreement",
            party=party,
            owner="Morgan",
            kind="Services",
            unit="Technology",
        )
        text = "\n".join(lines)

        def source(txt):
            return dict(file=("fixture.txt", txt.encode()))

        c = post(
            client,
            "create",
            data={"metadata": json.dumps(meta)},
            files=source(text.replace("80,000", "25,000")),
        )
        ids[party] = c["id"]
        if party == "Aspen":
            post(
                client,
                "records/" + c["id"] + "/version",
                data=dict(rev=c["rev"]),
                files=source(text),
            )
    return ids


def check_sources(result, party, ids, suite):
    return all(
        p["id"] == ids[party]
        and p["version"] == (2 if party == "Aspen" else 1)
        and p["page"] == 1
        and p["quote"] == suite.FACTS[party][int(p["section"].split(".")[0]) - 1]
        for p in result["results"]
    )


def evaluate(c, ids, method, suite=cases):
    details = []
    for party, i, q in suite.LOOKUPS + [(p, None, q) for p, q in suite.NEGATIVES]:
        r = post(c, method, json=dict(question=q, id=ids[party]))
        quotes = [p["quote"] for p in r["results"]]
        rank = (
            quotes.index(suite.FACTS[party][i]) + 1
            if i is not None and suite.FACTS[party][i] in quotes
            else 0
        )
        ok = (rank == 1) if i is not None else not quotes
        details.append(
            dict(
                party=party,
                question=q,
                gold=i,
                rank=rank,
                returned=bool(quotes),
                correct=ok,
                score=r.get("confidence"),
                faithful=check_sources(r, party, ids, suite),
                top=quotes[0] if quotes else "",
            )
        )
    pos = details[: len(suite.LOOKUPS)]
    neg = details[len(suite.LOOKUPS) :]
    returned = [x for x in details if x["returned"]]
    tp = sum(x["correct"] for x in pos)
    scores = [x for x in details if x["score"] is not None and x["returned"]]
    calibration = {}
    if scores:
        bins = []
        for i in range(5):
            b = [x for x in scores if i / 5 <= x["score"] < (i + 1) / 5]
            if b:
                bins.append(
                    dict(
                        n=len(b),
                        mean=round(statistics.mean(x["score"] for x in b), 4),
                        accuracy=rate(sum(x["correct"] for x in b), len(b)),
                    )
                )
        calibration = dict(
            n=len(scores),
            bins=bins,
            brier=round(
                statistics.mean((x["score"] - int(x["correct"])) ** 2 for x in scores),
                4,
            ),
            ece=round(
                sum(abs(b["mean"] - b["accuracy"]) * b["n"] for b in bins)
                / len(scores),
                4,
            ),
        )
    return dict(
        total=len(details),
        answers=len(returned),
        correct=sum(x["correct"] for x in details),
        accuracy=rate(sum(x["correct"] for x in details), len(details)),
        coverage=rate(len(returned), len(details)),
        citation_accuracy=rate(tp, len(pos)),
        precision=rate(tp, len(returned)),
        recall_at_3=rate(sum(1 <= x["rank"] <= 3 for x in pos), len(pos)),
        mrr=round(sum(1 / x["rank"] for x in pos if x["rank"]) / len(pos), 4),
        abstention=rate(sum(x["correct"] for x in neg), len(neg)),
        source_integrity=rate(sum(x["faithful"] for x in returned), len(returned)),
        calibration=calibration,
        cases=details,
    )


def tools(c, ids):
    cases = []
    for p, q, goal in GOALS:
        r = post(c, "agent", json=dict(question=q, id=ids[p]))
        cases.append(
            dict(
                goal=goal,
                predicted=r["goal"],
                question=q,
                correct=r["goal"] == goal,
                state=r["state"],
            )
        )
    return dict(
        accuracy=rate(sum(x["correct"] for x in cases), len(cases)), cases=cases
    )


def performance(c, ids):
    def run(i, method):
        p, _, q = LOOKUPS[i % len(LOOKUPS)]
        start = time.perf_counter()
        post(c, method, json=dict(id=ids[p], question=q))
        return (time.perf_counter() - start) * 1000

    def batch(workers, method):
        with ThreadPoolExecutor(max_workers=workers) as pool:
            start = time.perf_counter()
            values = list(pool.map(lambda i: run(i, method), range(99)))
        return dict(
            workers=workers,
            n=len(values),
            requests_per_second=round(len(values) / (time.perf_counter() - start), 2),
            **distribution(values),
        )

    return {k: [batch(n, k) for n in [1, 4]] for k in ["ask", "agent"]}


def extraction():
    from reportlab.pdfgen.canvas import Canvas
    from reportlab.lib.utils import ImageReader
    from PIL import Image, ImageDraw, ImageFont
    from io import BytesIO

    lines = [
        "Counterparty: Slate Systems",
        "Effective date: 2027-05-03",
        "Expiry date: 2028-05-02",
        "Owner: Casey Mills",
        "Contract value: MYR 78000",
    ]
    expected = dict(
        party="Slate Systems",
        start="2027-05-03",
        end="2028-05-02",
        owner="Casey Mills",
        value="MYR 78000",
    )
    f = BytesIO()
    canvas = Canvas(f)
    image = Image.new("RGB", (1450, 550), "white")
    ImageDraw.Draw(image).multiline_text(
        (50, 55),
        "\n".join(lines),
        font=ImageFont.truetype("DejaVuSans.ttf", 61),
        fill="black",
        spacing=21,
    )
    canvas.drawImage(ImageReader(image), 8, 400, 575, 218)
    canvas.showPage()
    canvas.save()
    start = time.perf_counter()
    pages = extract("scan.pdf", f.getvalue())
    got = fields(pages)
    return dict(
        exact=sum(got.get(k) == v for k, v in expected.items()),
        fields=len(expected),
        confidence=pages[0]["confidence"],
        ms=round((time.perf_counter() - start) * 1000, 1),
        observed=got,
    )


def clause_test():
    examples = [
        ("Provider shall retain these records.", True),
        ("The licensee must return the keys.", True),
        ("The client will pay within 60 days.", True),
        ("The vendor is required to keep a log.", True),
        ("Supplier agrees to provide training.", True),
        ("Reports are due each quarter.", True),
        ("The annual fee is payable in January.", True),
        ("The contents are confidential.", False),
        ("The contract ends in June.", False),
        ("The client may request a copy.", False),
        ("Neither party will be liable for delays.", False),
        ("This deed is governed by English law.", False),
        ("Liability is capped at MYR 2,000.", False),
    ]
    expected = {text for text, y in examples if y}
    predicted = {
        x["quote"]
        for x in analyze(
            list(passages([{"text": "\n".join(t for t, _ in examples)}])), "Services"
        )["obligations"]
    }
    tp = len(expected & predicted)
    return dict(
        n=len(examples),
        precision=rate(tp, len(predicted)),
        recall=rate(tp, len(expected)),
        f1=rate(2 * tp, len(expected) + len(predicted)),
        missed=sorted(expected - predicted),
        false_positive=sorted(predicted - expected),
    )


def main():
    start = time.perf_counter()
    with (
        tempfile.TemporaryDirectory() as d,
        patch.dict(
            os.environ,
            CIH_DB=d + "/bench.sqlite",
            CIH_DEMO="1",
            CIH_EMPTY="1",
            CIH_OLLAMA_MODEL="",
            CIH_SCAN="",
        ),
        patch("api.main.credentials", {}),
        TestClient(app, headers={"X-Hub": "1"}) as c,
    ):
        post(c, "login", json={"user": "legal"})
        ready = time.perf_counter()
        ids = populate(c)
        results = {
            "python": sys.version.split()[0],
            "platform": platform.machine(),
            "corpus_hash": hashlib.sha256(
                Path("evaluation/cases.py").read_bytes()
            ).hexdigest(),
            "startup_ms": round((ready - start) * 1000, 1),
            "intake_ms": round((time.perf_counter() - ready) * 1000, 1),
        }
        for k in ["ask", "agent"]:
            results[k] = evaluate(c, ids, k)
            print(k, {key: v for key, v in results[k].items() if key != "cases"})
            print([x["question"] for x in results[k]["cases"] if not x["correct"]])
        results["routing"] = tools(c, ids)
        print([x for x in results["routing"]["cases"] if not x["correct"]])
        conflict = post(
            c,
            "agent",
            json={"id": ids["Cedar"], "question": "What is the liability cap?"},
        )
        results["conflict_detected"] = conflict["state"] == "conflict" and set(
            p["quote"] for p in conflict["results"]
        ) == set(cases.FACTS["Cedar"][:2])
        results["obligations"] = clause_test()
        results["ocr"] = extraction()
        results["performance"] = performance(c, ids)
        second = populate(c, challenge)
        results["challenge_hash"] = hashlib.sha256(
            Path("evaluation/challenge.py").read_bytes()
        ).hexdigest()
        results["challenge"] = {
            k: evaluate(c, second, k, challenge) for k in ["ask", "agent"]
        }
        final_ids = populate(c, validation)
        results["validation_hash"] = hashlib.sha256(
            Path("evaluation/validation.py").read_bytes()
        ).hexdigest()
        results["validation"] = {
            k: evaluate(c, final_ids, k, validation) for k in ["ask", "agent"]
        }
        results["max_rss_kib_linux"] = resource.getrusage(
            resource.RUSAGE_SELF
        ).ru_maxrss
        print(results["performance"], results["ocr"], results["obligations"])
        Path("evaluation/results.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
