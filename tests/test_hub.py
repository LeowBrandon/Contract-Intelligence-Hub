import os, json, hashlib, unittest
from io import BytesIO
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
from fastapi.testclient import TestClient
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import ImageReader
from PIL import Image, ImageDraw, ImageFont
from docx import Document
from api.main import app
from api.intake import extract, fields
from api.intelligence import analyze, passages
from api.rerank import select_passages


class Hub(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(
            patch.dict(
                os.environ,
                CIH_DB=str(Path(tmp.name) / "test.db"),
                CIH_DEMO="1",
                CIH_EMPTY="",
                CIH_SCAN="",
                CIH_OLLAMA_MODEL="",
            )
        )
        self.enterContext(patch("api.main.credentials", {}))
        self.c = self.enterContext(TestClient(app, headers={"X-Hub": "1"}))
        self.login("legal")

    def login(self, user):
        self.assertEqual(
            self.c.post("/api/login", json={"user": user}).status_code, 200
        )

    def rows(self):
        return self.c.get("/api/register").json()["records"]

    def ask(self, q, **opts):
        return self.c.post("/api/ask", json={"question": q, **opts}).json()

    def create(self, **opts):
        meta = {
            "title": "Pilot",
            "party": "Kestrel",
            "owner": "Mei Tan",
            "kind": "SLA",
            "unit": "Technology",
            **opts,
        }
        r = self.c.post(
            "/api/create",
            data={"metadata": json.dumps(meta)},
            files={
                "file": (
                    "a.txt",
                    b"Moonbeam pricing is confidential. Liability is uncapped.",
                )
            },
        )
        self.assertEqual(r.status_code, 200, r.text)
        return r.json()

    def test_password_logout_and_csrf(self):
        self.c.post("/api/logout")
        self.assertEqual(self.c.get("/api/register").status_code, 401)
        self.assertEqual(
            self.c.post(
                "/api/login", headers={"X-Hub": "0"}, json={"user": "legal"}
            ).status_code,
            403,
        )
        with patch("api.main.credentials", {"owner": "fixture"}):
            self.assertEqual(
                self.c.post("/api/login", json={"user": "legal"}).status_code, 401
            )
            self.assertEqual(
                self.c.post(
                    "/api/login", json={"user": "owner", "password": "fixture"}
                ).status_code,
                200,
            )

    def test_negative_access(self):
        c = self.create(classification="Restricted")
        for u in ["sales", "finance", "owner", "admin", "management"]:
            self.login(u)
            self.assertNotIn(c["id"], [row["id"] for row in self.rows()])
            base = "/api/records/" + c["id"]
            self.assertEqual(self.c.get(base).status_code, 404)
            self.assertIn(self.c.get(base + "/source?v=1").status_code, [403, 404])
            for literal in (True, False):
                result = self.ask("Moonbeam", literal=literal)
                self.assertFalse(result.get("results"))
                self.assertNotIn("Kestrel", str(result))
            if u == "admin":
                self.assertEqual(self.rows(), [])

    def test_cited_answers(self):
        a = self.ask("What liability cap was agreed with Linear?")
        self.assertIn("MYR 24,000", a["summary"])
        hit = a["results"][0]
        self.assertEqual(hit["version"], 2)
        d = self.c.get("/api/records/" + hit["id"]).json()
        self.assertIn(hit["quote"], d["pages"][hit["page"] - 1]["text"])
        self.assertFalse(
            self.ask("What liability cap was agreed with UnlistedParty?")["results"]
        )
        self.assertFalse(self.ask("which helicopters?")["results"])
        self.assertTrue(self.ask("financial exposure")["results"])
        self.assertEqual(
            len(
                self.ask("Which active agreements renew in the next 90 days?")[
                    "results"
                ]
            ),
            4,
        )
        self.assertTrue(
            all(
                "automatically" in h["related"]["quote"]
                for h in self.ask("Which active agreements renew in the next 90 days?")[
                    "results"
                ]
            )
        )
        self.assertEqual(
            len(
                self.ask(
                    "Which active agreements have renewal notice dates in the next 90 days?"
                )["results"]
            ),
            5,
        )
        self.assertFalse(self.ask("Which helicopters in the next 90 days?")["results"])
        self.assertTrue(self.ask("monthly performance report", literal=True)["results"])

    def test_approval_and_lineage(self):
        self.login("owner")
        c = self.create()
        path = "/api/records/" + c["id"]

        def update(state, note="Pilot decision"):
            return self.c.post(
                path, json={"rev": c["rev"], "status": state, "note": note}
            )

        self.assertEqual(update("Approved").status_code, 422)
        c = update("Under Review").json()
        self.assertEqual(update("Approved").status_code, 403)
        self.login("legal")
        self.assertEqual(update("Approved", "").status_code, 422)
        c = update("Approved").json()
        c = update("Signed/Active").json()
        self.assertTrue(c["signed"])
        self.assertEqual(
            self.c.post(path, json={"rev": 1, "note": "stale"}).status_code, 409
        )
        new = self.c.post(
            path + "/version",
            data={"rev": c["rev"]},
            files={"file": ("b.txt", b"Updated contract terms.")},
        ).json()
        self.assertEqual(
            (new["version"], new["status"], new["signed"]), (2, "Draft", False)
        )
        self.assertFalse(self.ask("Moonbeam")["results"])
        self.assertEqual(
            hashlib.sha256(self.c.get(path + "/source?v=1").content).hexdigest(),
            c["checksum"],
        )
        detail = self.c.get(path + "?v=1").json()
        self.assertIn("Moonbeam", detail["pages"][0]["text"])
        self.assertTrue(any("Downloaded" in e["action"] for e in detail["events"]))

    def test_draft_and_validation(self):
        base = {
            "party": "A",
            "unit": "Finance",
            "owner": "B",
            "title": "Test",
            "kind": "NDA",
        }

        def draft(meta):
            return self.c.post(
                "/api/create",
                data={
                    "metadata": json.dumps(meta),
                    "template": "NDA",
                    "scope": "Research",
                },
            )

        self.assertEqual(
            draft(dict(base, start="2027-01-01", end="2026-01-01")).status_code, 422
        )
        c = draft(base).json()
        self.assertEqual(c["precedent"], "Unverified")
        self.assertIn(
            "DRAFT FOR REVIEW",
            self.c.get("/api/records/" + c["id"] + "/source?v=1").text,
        )
        for f in ["bad.pdf", "bad.docx", "bad.exe"]:
            self.assertEqual(
                self.c.post("/api/preview", files={"file": (f, b"abc")}).status_code,
                422,
            )

    def test_docx(self):
        f = BytesIO()
        doc = Document()
        doc.add_paragraph("Counterparty: Example Ltd")
        doc.save(f)
        self.assertEqual(
            fields(extract("doc.docx", f.getvalue()))["party"], "Example Ltd"
        )

    def test_pdf_and_ocr(self):
        f = BytesIO()
        pdf = Canvas(f)
        pdf.drawString(30, 700, "Counterparty: Sample invoice company")
        pdf.showPage()
        im = Image.new("RGB", (1400, 200), "white")
        ImageDraw.Draw(im).text(
            (35, 40),
            "Contract renewal notice",
            font=ImageFont.truetype("DejaVuSans.ttf", 78),
            fill="black",
        )
        pdf.drawImage(ImageReader(im), 18, 490, 560, 80)
        pdf.showPage()
        pdf.save()
        pages = extract("file.pdf", f.getvalue())
        self.assertEqual(len(pages), 2)
        self.assertIn("renewal", pages[1]["text"])
        self.assertGreater(pages[1]["confidence"], 50)
        self.assertEqual(fields(pages)["party"], "Sample invoice company")

    def test_conflict_and_obligations(self):
        source = "Liability is capped at MYR 120.\nLiability is uncapped.\nSupplier must provide weekly reports."
        a = analyze(list(passages([{"text": source}])), "Services")
        self.assertIn("conflict", a["flags"][0]["reason"])
        self.assertEqual(len(a["obligations"]), 1)

    def test_model_constrained_to_candidates(self):
        with (
            patch.dict(os.environ, CIH_OLLAMA_MODEL="mock"),
            patch("http.client.HTTPConnection") as conn,
        ):
            r = conn.return_value.getresponse.return_value
            r.status = 200
            examples = [
                dict(party="a", quote="example"),
                dict(party="b", quote="other"),
            ]
            for ids, expected in [([1], [examples[1]]), ([], []), ([99], examples)]:
                r.read.return_value = json.dumps(
                    dict(response=json.dumps(dict(ids=ids)))
                )
                self.assertEqual(select_passages("query", examples)[0], expected)
