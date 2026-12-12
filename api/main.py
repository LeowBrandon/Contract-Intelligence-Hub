import json
import os
import secrets
import time
import uuid
from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path
from urllib.parse import quote

from fastapi import Depends, FastAPI, Form, HTTPException, Request, Response, UploadFile
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from .intake import LIMIT, extract, fields
from .intelligence import BOOK, analyze, answer
from .storage import (
    LABELS,
    ROLES,
    candidates,
    chunks,
    database,
    event,
    get,
    init,
    now,
    save,
    visible,
)


@asynccontextmanager
async def lifespan(app):
    init()
    yield


app = FastAPI(lifespan=lifespan)
sessions = {}
credentials = json.loads(os.environ.get("CIH_PASSWORDS", "{}"))


@app.middleware("http")
async def protect(request: Request, call_next):
    if (
        request.headers.get("content-length", "").isdigit()
        and int(request.headers["content-length"]) > LIMIT + 65536
    ):
        return Response(
            status_code=413,
            content='{"detail":"Upload limit is 10 MB."}',
            media_type="application/json",
        )
    if (
        request.url.path.startswith("/api/")
        and request.method != "GET"
        and request.headers.get("x-hub") != "1"
    ):
        return Response(status_code=403)
    r = await call_next(request)
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["X-Frame-Options"] = "DENY"
    if request.url.path.startswith("/api/"):
        r.headers["Cache-Control"] = "no-store"
    return r


def identity(request: Request):
    user, expiry = sessions.get(request.cookies.get("hub"), ("", 0))
    if time.time() >= expiry:
        raise HTTPException(401, "Sign in again.")
    return user


@app.get("/api/session")
def session(request: Request):
    try:
        user = identity(request)
    except HTTPException:
        user = ""
    return dict(user=user, roles=ROLES, demo=not credentials)


@app.post("/api/login")
def login(body: dict, response: Response, request: Request):
    user = body.get("user")
    if (
        not isinstance(user, str)
        or user not in ROLES
        or (
            credentials
            and (
                not credentials.get(user)
                or not secrets.compare_digest(
                    str(body.get("password", "")).encode(), credentials[user].encode()
                )
            )
        )
    ):
        raise HTTPException(401, "Check your account and password.")
    sessions.pop(request.cookies.get("hub"), None)
    token = secrets.token_urlsafe()
    sessions[token] = (user, time.time() + 28800)
    response.set_cookie(
        "hub",
        token,
        httponly=True,
        samesite="strict",
        secure=request.url.scheme == "https",
        max_age=28800,
    )
    with database(True) as db:
        event(db, "", user, "Signed in")
    return dict(user=user)


@app.post("/api/logout")
def logout(request: Request, response: Response):
    sessions.pop(request.cookies.get("hub"), None)
    response.delete_cookie("hub")


class Meta(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, str_max_length=250)
    title: str = Field(min_length=1)
    party: str = Field(min_length=1)
    kind: str = Field(min_length=1)
    unit: str = Field(min_length=1)
    department: str = ""
    owner: str = Field(min_length=1)
    reviewer: str = "Alex Morgan"
    start: str = ""
    end: str = ""
    due: str = ""
    notice: str = ""
    action: str = ""
    value: str = ""
    law: str = ""
    classification: str = "Internal"
    hardcopy: str = ""
    digitisation: str = "Born digital"


def validate(meta, user):
    if user not in ("owner", "legal") or (
        user == "owner"
        and (meta.unit != "Technology" or meta.classification == "Restricted")
    ):
        raise HTTPException(403, "Outside your business scope.")
    if meta.unit not in ["Technology", "Finance", "Commercial"]:
        raise HTTPException(422, "Invalid business unit.")
    if meta.reviewer != ROLES["legal"][0]:
        raise HTTPException(422, "Select the registered reviewer.")
    if meta.classification not in ["Restricted", "Confidential", "Internal"]:
        raise HTTPException(422, "Invalid classification.")
    for d in [meta.start, meta.end, meta.due, meta.notice]:
        if d:
            try:
                if date.fromisoformat(d).isoformat() != d:
                    raise ValueError()
            except ValueError:
                raise HTTPException(422, "Use valid ISO dates.")
    if meta.end and ((meta.start > meta.end) or (meta.notice > meta.end)):
        raise HTTPException(422, "Expiry precedes start or notice.")
    return meta.model_dump()


def can_edit(user):
    if user not in ("owner", "legal"):
        raise HTTPException(403, "Editing not permitted.")


def version_check(c, rev):
    if c["rev"] != rev:
        raise HTTPException(409, "Record changed. Reopen it before saving.")


@app.get("/api/register")
def register(user=Depends(identity)):
    with database() as db:
        rows = visible(db, user)
        if user == "management":
            for c in rows:
                for k in [
                    "value",
                    "hardcopy",
                    "context",
                    "checksum",
                    "filename",
                    "action",
                    "due",
                ]:
                    c[k] = ""
        events = (
            [
                dict(r)
                for r in db.execute(
                    "SELECT * FROM events WHERE id='' ORDER BY rowid DESC LIMIT 50"
                )
            ]
            if user == "admin"
            else []
        )
        return dict(
            records=sorted(rows, key=lambda c: c["updated"], reverse=True),
            events=events,
            book={k: v[1] for k, v in BOOK.items()}
            if user in ["legal", "owner"]
            else {},
        )


@app.post("/api/preview")
def preview(file: UploadFile, user=Depends(identity)):
    can_edit(user)
    pages = extract(file.filename, file.file.read(LIMIT + 1))
    return dict(
        fields=fields(pages),
        pages=len(pages),
        ocr=[p["confidence"] for p in pages if p.get("confidence") is not None],
        sample=pages[0]["text"][:1200],
    )


@app.post("/api/create")
def create(
    metadata: str = Form(),
    file: UploadFile | None = None,
    template: str = Form(""),
    scope: str = Form(""),
    user=Depends(identity),
):
    try:
        meta = Meta.model_validate_json(metadata)
    except ValueError:
        raise HTTPException(422, "Check the required registration fields.")
    c = validate(meta, user)
    if template:
        if (
            template not in ["Services", "NDA"]
            or not scope.strip()
            or len(scope) > 2000
        ):
            raise HTTPException(422, "Check template and scope.")
        terms = (
            ["Confidentiality", "Governing law"]
            if template == "NDA"
            else ["Payment", "Liability", "Termination", "Renewal", "Governing law"]
        )
        text = f"""DRAFT FOR REVIEW · Sample {template} v1 · Unverified
{meta.title}
Counterparty: {meta.party}
Effective date: {meta.start or "[insert date]"}
Expiry date: {meta.end or "[insert date]"}
Contract value: {meta.value or "[insert value]"}

Scope: {scope}
""" + "\n".join(f"{k}: {BOOK[k][1]}" for k in terms)
        data = text.encode()
        name = "review-draft.txt"
        c.update(law="Malaysia", kind=template)
    elif file:
        name = Path(file.filename).name
        data = file.file.read(LIMIT + 1)
    else:
        raise HTTPException(422, "Attach a source.")
    pages = extract(name, data)
    c.update(
        id=uuid.uuid4().hex,
        created=now(),
        status="Draft",
        signed=False,
        precedent="Unverified",
        context="",
        sample=False,
    )
    with database(True) as db:
        return save(
            db,
            c,
            user,
            "Generated draft" if template else "Registered",
            file=(name, data, pages),
        )


@app.post("/api/ask")
def ask(body: dict, user=Depends(identity)):
    if user in ["management", "admin"]:
        raise HTTPException(403, "Sources unavailable for this role.")
    q = str(body.get("question", "")).strip()
    if not q or len(q) > 400:
        raise HTTPException(422, "Enter a question up to 400 characters.")
    with database() as db:
        authorized = [
            c for c in visible(db, user) if not body.get("id") or c["id"] == body["id"]
        ]
        corpus = candidates(db, authorized, q, body.get("literal"))
    if body.get("literal"):
        hits = [
            dict(
                **p,
                id=c["id"],
                version=c["version"],
                title=c["title"],
                party=c["party"],
                status=c["status"],
            )
            for c, source in corpus
            for p in source
            if q.casefold() in p["quote"].casefold()
        ]
        result = dict(
            summary=f"{len(hits)} passage(s) containing this phrase. Showing up to 100.",
            results=hits[:100],
            engine="Literal search",
        )
    else:
        result = answer(q, corpus)
    with database(True) as db:
        event(db, "", user, "Source search", str(len(result["results"])) + " results")
    return result


@app.get("/api/records/{id}")
def detail(id: str, v: int = 0, user=Depends(identity)):
    with database(True) as db:
        c = get(db, id, user)
        if user == "management":
            raise HTTPException(404, "Record unavailable.")
        version = v or c["version"]
        row = db.execute(
            "SELECT pages FROM versions WHERE id=? AND version=?", (id, version)
        ).fetchone()
        if not row:
            raise HTTPException(404, "Version unavailable.")
        versions = [
            dict(r)
            for r in db.execute(
                "SELECT version,name,created,author,checksum FROM versions WHERE id=? ORDER BY version DESC",
                (id,),
            )
        ]
        events = [
            dict(r)
            for r in db.execute(
                "SELECT * FROM events WHERE id=? ORDER BY rowid DESC", (id,)
            )
        ]
        source = chunks(db, c, version)
        event(db, id, user, "Viewed v" + str(version))
        return dict(
            record=c,
            versions=versions,
            events=events,
            pages=json.loads(row[0]),
            analysis=analyze(source, c["kind"]),
            version=version,
        )


@app.get("/api/records/{id}/source")
def download(id: str, v: int, user=Depends(identity)):
    can_edit(user)
    with database(True) as db:
        get(db, id, user)
        row = db.execute(
            "SELECT name,body FROM versions WHERE id=? AND version=?", (id, v)
        ).fetchone()
        if not row:
            raise HTTPException(404, "Record unavailable.")
        event(db, id, user, "Downloaded v" + str(v))
        return Response(
            row["body"],
            media_type="application/octet-stream",
            headers={
                "Content-Disposition": "attachment; filename*=UTF-8''"
                + quote(row["name"], safe="")
            },
        )


@app.post("/api/records/{id}/version")
def replace(id: str, file: UploadFile, rev: int = Form(), user=Depends(identity)):
    can_edit(user)
    with database() as db:
        get(db, id, user)
    name = Path(file.filename).name
    data = file.file.read(LIMIT + 1)
    pages = extract(name, data)
    with database(True) as db:
        c = get(db, id, user)
        version_check(c, rev)
        c.update(status="Draft", signed=False, precedent="Unverified", context="")
        return save(
            db, c, user, "New source · approval reset", file=(name, data, pages)
        )


class Change(BaseModel):
    rev: int
    meta: Meta | None = None
    note: str = Field(default="", max_length=3000)
    status: str = ""
    precedent: str = ""


@app.post("/api/records/{id}")
def change(id: str, body: Change, user=Depends(identity)):
    can_edit(user)
    with database(True) as db:
        c = get(db, id, user)
        version_check(c, body.rev)
        note = body.note.strip()
        action = "Comment"
        if body.meta:
            data = validate(body.meta, user)
            if body.status or body.precedent:
                raise HTTPException(422, "Save edits separately.")
            changed = [k for k in data if data[k] != c[k]]
            if c["status"] in ["Approved", "Signed/Active"] and any(
                k not in ["action", "reviewer", "due", "hardcopy", "digitisation"]
                for k in changed
            ):
                raise HTTPException(
                    409, "Upload a new version before changing approved terms."
                )
            c.update(data)
            action = "Edited " + ", ".join(changed)
        elif body.status:
            target = body.status
            edges = {
                "Draft": ["Under Review"],
                "Under Review": ["Approved", "Draft"],
                "Approved": ["Signed/Active"],
                "Signed/Active": ["Expired", "Terminated", "Superseded"],
            }
            if target not in edges.get(c["status"], []) + (
                ["Archived"] if c["status"] != "Archived" else []
            ):
                raise HTTPException(422, "Invalid transition.")
            if target != "Under Review" and user != "legal":
                raise HTTPException(403, "Legal review required.")
            if (
                target in ["Approved", "Signed/Active"]
                and c["reviewer"] != ROLES[user][0]
            ):
                raise HTTPException(403, "Assigned reviewer required.")
            if not note:
                raise HTTPException(422, "Record the decision or evidence.")
            action = c["status"] + " → " + target
            c["status"] = target
            if target == "Signed/Active":
                c["signed"] = True
            if target == "Superseded":
                c["precedent"] = "Superseded"
        elif body.precedent:
            if user != "legal" or body.precedent not in LABELS or not note:
                raise HTTPException(403, "Reviewer and supporting evidence required.")
            if body.precedent.startswith("Approved") and c["status"] not in [
                "Approved",
                "Signed/Active",
            ]:
                raise HTTPException(422, "Approve the record first.")
            action = "Precedent · " + body.precedent
            c.update(precedent=body.precedent, context=note)
        elif not note:
            raise HTTPException(422, "Enter a comment.")
        return save(db, c, user, action, note)


if Path("dist").is_dir():
    app.mount("/", StaticFiles(directory="dist", html=True))
