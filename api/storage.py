import hashlib
import json
import os
import sqlite3
import uuid
import threading
from contextlib import contextmanager
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from fastapi import HTTPException

from . import semantic
from .intelligence import passages, tokens, topics, BOOK

ROLES = {
    "legal": ("Alex Morgan", "Legal reviewer", "All"),
    "owner": ("Mei Tan", "BU owner", "Technology"),
    "sales": ("Daniel Lee", "Sales", "Commercial"),
    "finance": ("Maya Chen", "Finance", "Finance"),
    "management": ("Sam Wong", "Management", "All"),
    "admin": ("Ravi Kumar", "System admin", "None"),
}
STATES = [
    "Draft",
    "Under Review",
    "Approved",
    "Signed/Active",
    "Expired",
    "Terminated",
    "Superseded",
    "Archived",
]
LABELS = [
    "Unverified",
    "Approved Standard",
    "Approved Exception",
    "Negotiated Outcome",
    "Superseded",
]


def now():
    return datetime.now(UTC).isoformat()


_writes = threading.Lock()


@contextmanager
def database(write=False):
    demo = os.getenv("CIH_DEMO") == "1"
    path = Path(
        os.getenv("CIH_DB", ".data/demo.sqlite" if demo else ".data/pilot.sqlite")
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    if write:
        _writes.acquire()
    try:
        if write:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("PRAGMA synchronous=FULL")
        with db:
            db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield db
    finally:
        db.close()
        if write:
            _writes.release()


def event(db, id, user, action, detail=""):
    db.execute(
        "INSERT INTO events VALUES(?,?,?,?,?)",
        (id, now(), ROLES[user][0], action, detail),
    )


def save(db, c, user, action, detail="", file=None, vectors=None):
    c["updated"] = now()
    c["rev"] = c.get("rev", 0) + 1
    if file:
        name, data, pages = file
        c["version"] = c.get("version", 0) + 1
        c["checksum"] = hashlib.sha256(data).hexdigest()
        c["filename"] = name
        db.execute(
            "INSERT INTO versions VALUES(?,?,?,?,?,?,?,?)",
            (
                c["id"],
                c["version"],
                name,
                data,
                json.dumps(pages),
                c["checksum"],
                c["updated"],
                ROLES[user][0],
            ),
        )
        if vectors is not None:
            db.executemany(
                "INSERT INTO embeddings VALUES (?,?,?,?,?)",
                [
                    (c["id"], c["version"], p["page"], p["section"], vec)
                    for p, vec in zip(passages(pages), vectors, strict=True)
                ],
            )
        db.executemany(
            "INSERT INTO chunks VALUES(?,?,?,?,?)",
            [
                (c["id"], c["version"], p["page"], p["section"], p["quote"])
                for p in passages(pages)
            ],
        )
    db.execute("INSERT OR REPLACE INTO records VALUES(?,?)", (c["id"], json.dumps(c)))
    event(db, c["id"], user, action + " · v" + str(c["version"]), detail)
    return c


def allowed(c, user):
    if user == "legal":
        return True
    if user == "admin" or c["classification"] == "Restricted":
        return False
    if user == "management":
        return c["classification"] == "Internal" and c["status"] in [
            "Approved",
            "Signed/Active",
        ]
    return c["unit"] == ROLES[user][2] and (
        user == "owner" or c["classification"] == "Internal"
    )


def visible(db, user):
    return [
        c
        for row in db.execute("SELECT data FROM records")
        if allowed(c := json.loads(row[0]), user)
    ]


def get(db, id, user):
    row = db.execute("SELECT data FROM records WHERE id=?", (id,)).fetchone()
    if not row or not allowed(c := json.loads(row[0]), user):
        raise HTTPException(404, "Record unavailable.")
    return c


def chunks(db, c, v=None):
    return [
        dict(r)
        for r in db.execute(
            "SELECT page,section,quote FROM chunks WHERE id=? AND version=? ORDER BY rowid",
            (c["id"], v or c["version"]),
        )
    ]


def candidates(db, records, question, literal):
    """Limit reads to current, authorized IDs. No corpus-wide rank or count."""
    import re

    by_id = {r["id"]: [] for r in records}
    if not by_id:
        return []
    terms = tokens(question)
    for topic in topics(terms):
        terms.update(BOOK[topic][0].split())
    expr = " OR ".join('"' + t + '"' for t in sorted(terms))
    if literal or not expr or re.search(r"next \d{1,3} days?", question, re.I):
        return [(c, chunks(db, c)) for c in records]
    for r in db.execute(
        """
        SELECT c.id,c.page,c.section,c.quote FROM search
        JOIN chunks c ON search.rowid=c.rowid
        JOIN records r ON c.id=r.id AND c.version=json_extract(r.data,'$.version')
        WHERE search MATCH ? AND c.id IN (SELECT value FROM json_each(?))
        ORDER BY c.rowid""",
        (expr, json.dumps(list(by_id))),
    ):
        by_id[r["id"]].append({k: r[k] for k in ("page", "section", "quote")})
    return [(c, by_id[c["id"]]) for c in records]


def init():
    with database(True) as db:
        db.execute("CREATE TABLE IF NOT EXISTS records(id TEXT PRIMARY KEY,data TEXT)")
        db.execute(
            "CREATE TABLE IF NOT EXISTS versions(id,version,name,body,pages,checksum,created,author,PRIMARY KEY(id,version))"
        )
        db.execute("CREATE TABLE IF NOT EXISTS chunks(id,version,page,section,quote)")
        db.execute("CREATE INDEX IF NOT EXISTS source ON chunks(id,version)")
        db.execute(
            "CREATE INDEX IF NOT EXISTS citation ON chunks(id,version,page,section)"
        )
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='search'").fetchone():
            db.execute(
                "CREATE VIRTUAL TABLE search USING fts5(quote,content='chunks',content_rowid='rowid')"
            )
            db.execute("INSERT INTO search(search) VALUES('rebuild')")
            db.execute(
                "CREATE TRIGGER index_chunk AFTER INSERT ON chunks BEGIN INSERT INTO search(rowid,quote) VALUES(new.rowid,new.quote); END"
            )
        db.execute("CREATE TABLE IF NOT EXISTS events(id,created,actor,action,detail)")
        db.execute("CREATE INDEX IF NOT EXISTS history ON events(id)")
        db.execute("CREATE TABLE IF NOT EXISTS environment(mode TEXT NOT NULL)")
        mode = "demo" if os.getenv("CIH_DEMO") == "1" else "pilot"
        existing = db.execute("SELECT mode FROM environment").fetchone()
        if existing and existing[0] != mode:
            raise RuntimeError("Demo and pilot databases must be separate.")
        if not existing:
            if (
                mode == "demo"
                and db.execute("SELECT 1 FROM records LIMIT 1").fetchone()
            ):
                raise RuntimeError(
                    "Do not use an unmarked existing database in demo mode."
                )
            db.execute("INSERT INTO environment VALUES(?)", (mode,))
        if (
            mode == "demo"
            and not db.execute("SELECT 1 FROM records LIMIT 1").fetchone()
            and not os.getenv("CIH_EMPTY")
        ):
            seed(db)
        semantic.index(db)
        db.execute("""CREATE TABLE IF NOT EXISTS runs(
          token TEXT PRIMARY KEY,account TEXT,record TEXT,rev INTEGER,created REAL,tool TEXT,
          proposal TEXT,feedback INTEGER,consumed INTEGER DEFAULT 0)""")
        db.execute("""CREATE TABLE IF NOT EXISTS tasks(
          key TEXT PRIMARY KEY, record TEXT,version INTEGER,owner TEXT, due TEXT,
          title TEXT,page INTEGER,section TEXT,done INTEGER DEFAULT 0)""")
        db.execute("CREATE INDEX IF NOT EXISTS work ON tasks(record,due)")
        db.execute("""CREATE TABLE IF NOT EXISTS policy(
          version INTEGER PRIMARY KEY, body TEXT, evidence TEXT, author TEXT, created TEXT)""")


def seed(db):
    names = [
        "Linear",
        "Stripe",
        "Notion",
        "Figma",
        "Vercel",
        "Atlas",
        "Aperture",
        "Sora",
        "Cobalt",
        "Orbit",
        "Juniper",
        "Luma",
        "Vertex",
        "Forma",
        "Keystone",
        "Summit",
    ]
    titles = [
        "Master Services Agreement",
        "Payment Processing Agreement",
        "Mutual Non-Disclosure Agreement",
        "Enterprise Software License",
        "Cloud Hosting Agreement",
        "Distribution Agreement",
        "Consulting Services Agreement",
        "Support Agreement",
    ]
    kinds = [
        "Services",
        "Commercial",
        "NDA",
        "Software",
        "SLA",
        "Supply",
        "Services",
        "SLA",
    ]

    def day(n):
        return (date.today() + timedelta(days=n)).isoformat()

    for i in range(32):
        id = uuid.uuid4().hex
        title = titles[i % 8]
        party = names[i % 16] + (" Labs" if i >= 16 else "")
        unit = ["Technology", "Finance", "Commercial"][i % 3]
        status = [
            "Under Review",
            "Signed/Active",
            "Signed/Active",
            "Draft",
            "Signed/Active",
            "Approved",
            "Signed/Active",
            "Signed/Active",
        ][i % 8]
        if i in [15, 22, 30]:
            status = "Expired"
        if i in [19, 24]:
            status = "Signed/Active"
        active = status in ["Signed/Active", "Expired"]
        end = (
            -14
            if status == "Expired"
            else {1: 34, 2: 39, 4: 48, 7: 55, 9: 78}.get(i, 104 + (i * 17) % 360)
        )
        notice = end - 30
        start = day(-30 - i * 9)
        owner = ["Mei Tan", "Maya Chen", "Daniel Lee"][i % 3]
        value = "" if i % 8 == 2 else f"MYR {(i + 2) * 12000:,}"
        text = f"""{title}
Counterparty: {party}
Effective date: {start}
Expiry date: {day(end)}
Renewal notice date: {day(notice)}
Contract value: {value or "N/A"}

1. Scope
{party} will deliver the agreed services under Schedule A.
2. Payment
Invoices are payable within 30 days.
3. Liability
Liability is capped at MYR {(i + 2) * 12000:,} for direct losses.
4. Renewal
The agreement renews automatically unless either party provides notice 30 days before expiry.
5. Termination
Either party may terminate on 30 days written notice.
6. Confidentiality
Confidential information must be protected for three years.
7. Governing law
The laws of Malaysia govern this agreement.
8. Schedule A
The provider shall send a monthly performance report to {owner}.

Fictional pilot record. All company names and terms are illustrative."""
        if i % 8 == 2:
            text = (
                text.split("2. Payment")[0]
                + "2. Confidentiality\nConfidential information must be protected for three years.\n3. Governing law\nThe laws of Malaysia govern this agreement."
            )
        c = dict(
            id=id,
            title=title,
            party=party,
            unit=unit,
            department=unit,
            owner=owner,
            kind=kinds[i % 8],
            start=start,
            end=day(end),
            notice=day(notice),
            value=value,
            law="Malaysia" if i % 6 else "",
            signed=active,
            classification="Restricted"
            if i % 9 == 8
            else "Confidential"
            if i % 5 == 0
            else "Internal",
            hardcopy="",
            digitisation="Born digital",
            reviewer="Alex Morgan",
            action="Verify liability cap" if not active else "",
            due=day(3 - i) if not active else "",
            status=status,
            precedent=LABELS[i % 4] if active else LABELS[0],
            context="Illustrative outcome · sample review only" if active else "",
            created=day(-int(i**1.4)),
            sample=True,
        )
        if i == 0:
            old = text.replace("MYR 24,000", "MYR 12,000")
            save(
                db,
                c,
                "owner",
                "Sample intake",
                file=("Linear-v1.txt", old.encode(), [dict(text=old)]),
            )
        save(
            db,
            c,
            "legal",
            "Pilot import",
            file=(party + ".txt", text.encode(), [dict(text=text)]),
        )
        c["updated"] = c["created"] + "T09:00:00Z"
        db.execute("UPDATE records SET data=? WHERE id=?", (json.dumps(c), id))
