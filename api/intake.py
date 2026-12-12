"""Local, bounded file extraction. Never execute document content."""

import os
import csv
import re
import subprocess
import tempfile
import zipfile
from io import BytesIO
from pathlib import Path

from defusedxml import ElementTree as XML
from fastapi import HTTPException

LIMIT = 10 * 1024**2


def run(cmd, data=None):
    return subprocess.run(
        cmd, input=data, capture_output=True, check=True, timeout=25
    ).stdout


def pdf(data):
    pages = []
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "upload.pdf"
        path.write_bytes(data)
        info = run(["pdfinfo", path]).decode(errors="replace")
        count = int(re.search(r"Pages:\s+(\d+)", info)[1])
        if count > 50:
            raise ValueError("PDF limit is 50 pages.")
        body = run(["pdftotext", "-layout", path, "-"]).decode().split("\f")
        for n in range(1, count + 1):
            text = body[n - 1].strip()
            confidence = None
            if len(re.sub(r"\W", "", text)) < 24:
                image = run(
                    [
                        "pdftoppm",
                        "-f",
                        str(n),
                        "-l",
                        str(n),
                        "-scale-to",
                        "2200",
                        "-singlefile",
                        "-png",
                        path,
                    ]
                )
                words = run(
                    ["tesseract", "stdin", "stdout", "-l", "eng", "tsv"], image
                ).decode()
                lines = {}
                scores = []
                for row in csv.DictReader(
                    words.splitlines(), delimiter="\t", quoting=csv.QUOTE_NONE
                ):
                    if row["text"] and row["level"] == "5":
                        key = tuple(
                            row[k] for k in ["block_num", "par_num", "line_num"]
                        )
                        lines.setdefault(key, []).append(row["text"])
                        scores.append(float(row["conf"]))
                confidence = round(sum(scores) / max(len(scores), 1))
                text = "\n".join(" ".join(line) for line in lines.values()) or text
            pages.append(dict(text=text, confidence=confidence))
    return pages


def docx(data):
    with zipfile.ZipFile(BytesIO(data)) as z:
        name = "word/document.xml"
        if (
            name not in z.namelist()
            or z.getinfo(name).file_size > 8_000_000
            or any("vbaproject" in p.lower() for p in z.namelist())
        ):
            raise ValueError("Invalid, macro-enabled or oversized Word document.")
        tree = XML.fromstring(z.read(name))
        ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        return "\n".join(
            "".join(t.text or "" for t in p.iter(ns + "t")) for p in tree.iter(ns + "p")
        )


def extract(name, data):
    if not data or len(data) > LIMIT:
        raise HTTPException(413, "Choose a nonempty file up to 10 MB.")
    if os.getenv("CIH_SCAN"):
        if os.getenv("CIH_SCAN") != "clamav":
            raise HTTPException(503, "Unknown malware scanner configuration.")
        try:
            result = subprocess.run(
                ["clamscan", "--no-summary", "-"],
                input=data,
                capture_output=True,
                timeout=45,
            )
        except (OSError, subprocess.TimeoutExpired):
            raise HTTPException(503, "Malware scanning unavailable.")
        if result.returncode == 1:
            raise HTTPException(422, "File rejected by malware scanner.")
        if result.returncode != 0:
            raise HTTPException(503, "Malware scan failed.")
    ext = Path(name or "").suffix.lower()
    try:
        if ext == ".pdf" and data.startswith(b"%PDF-"):
            pages = pdf(data)
        elif ext == ".docx" and data.startswith(b"PK"):
            pages = [dict(text=docx(data))]
        elif ext == ".txt" and b"\0" not in data:
            pages = [dict(text=data.decode("utf-8-sig"))]
        else:
            raise ValueError("Use a valid PDF, DOCX or UTF-8 TXT file.")
        text = "\n".join(p["text"] for p in pages)
        if not text.strip() or len(text) > 400000 or text.count("\n") > 12000:
            raise ValueError("No readable text or over 400,000 characters.")
        return pages
    except (FileNotFoundError, subprocess.TimeoutExpired):
        raise HTTPException(
            422, "Check Poppler and Tesseract installation or try a smaller document."
        )
    except (
        ValueError,
        KeyError,
        IndexError,
        TypeError,
        zipfile.BadZipFile,
        subprocess.CalledProcessError,
        XML.ParseError,
    ) as e:
        raise HTTPException(
            422,
            str(e)
            if type(e) == ValueError
            else "Unable to read this document. Check format and encryption.",
        )


def fields(pages):
    text = "\n".join(p["text"] for p in pages)
    results = {}
    for key, pattern in {
        "title": "title",
        "party": "counterparty|supplier|vendor",
        "owner": "owner",
        "start": "effective date|start date",
        "end": "expiry date|expiration date|end date",
        "notice": "renewal notice date|notice date",
        "law": "governing law",
        "value": "contract value|value",
    }.items():
        m = re.search(
            rf"^(?:{pattern})[ \t]*:[ \t]*([^\n]+)", text, re.IGNORECASE | re.MULTILINE
        )
        if m:
            v = m[1].strip()
            if key in ["start", "end", "notice"] and not re.fullmatch(
                r"\d{4}-\d\d-\d\d", v
            ):
                continue
            results[key] = v[:200]
    return results
