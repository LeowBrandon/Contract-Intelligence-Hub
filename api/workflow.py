"""Versioned policy and explicit, expiring human confirmation of proposed actions."""

import json
import secrets
import time
from datetime import date
from typing import Literal
from fastapi import HTTPException
from pydantic import BaseModel, Field, ConfigDict
from .agent import execute
from .storage import ROLES, database, get, event, now, visible
from .intelligence import BOOK


def policy(db):
    r = db.execute("SELECT * FROM policy ORDER BY version DESC LIMIT 1").fetchone()
    if not r:
        return dict(
            version=0,
            body={k: v[1] for k, v in BOOK.items()},
            evidence="",
            author="",
            created="",
        )
    return {**dict(r), "body": json.loads(r["body"])}


class Policy(BaseModel):
    version: int
    body: dict[str, str]
    evidence: str = Field(min_length=5, max_length=1000)
    model_config = ConfigDict(str_strip_whitespace=True)


def publish(user, update):
    if user != "legal":
        raise HTTPException(403, "Legal reviewer required.")
    if set(update.body) != set(BOOK) or any(
        not 1 <= len(x.strip()) <= 1000 for x in update.body.values()
    ):
        raise HTTPException(
            422, "Include one position per topic, up to 1,000 characters each."
        )
    with database(True) as db:
        if policy(db)["version"] != update.version:
            raise HTTPException(409, "Policy changed. Reload before approving.")
        db.execute(
            "INSERT INTO policy VALUES(?,?,?,?,?)",
            (
                update.version + 1,
                json.dumps(update.body),
                update.evidence,
                ROLES[user][0],
                now(),
            ),
        )
        event(db, "", user, "Approved playbook v" + str(update.version + 1))
        return policy(db)


class Goal(BaseModel):
    question: str = Field(min_length=1, max_length=400)
    id: str = Field(default="", max_length=64)
    model_config = ConfigDict(str_strip_whitespace=True)


def run(user, body):
    if user in ("admin", "management"):
        raise HTTPException(403, "Unable to read sources.")
    with database() as db:
        rules = policy(db)
        result = execute(db, user, body.question, body.id, rules["body"])
        result["policy"] = rules["version"]
        if user not in ("legal", "owner"):
            for f in result.get("findings", []):
                f.pop("fallback", None)
        refs = {r["id"]: get(db, r["id"], user)["rev"] for r in result["results"]}
    token = secrets.token_urlsafe()
    proposal = result["proposal"] or {}
    with database(True) as db:
        if policy(db)["version"] != rules["version"]:
            raise HTTPException(409, "Policy has changed. Run again.")
        for id, rev in refs.items():
            if get(db, id, user)["rev"] != rev:
                raise HTTPException(409, "Sources changed. Run again.")
            event(db, id, user, "Agent · " + result["goal"], result["state"])
        db.execute("DELETE FROM runs WHERE created<?", (time.time() - 86400,))
        db.execute(
            "INSERT INTO runs(token,account,record,rev,created,tool,proposal) VALUES (?,?,?,?,?,?,?)",
            (
                token,
                user,
                proposal.get("record"),
                proposal.get("rev"),
                time.time(),
                result["goal"],
                json.dumps({**proposal, "policy": rules["version"]}),
            ),
        )
        event(db, "", user, "Agent · " + result["goal"], result["state"])
    return {**result, "token": token}


class Confirmation(BaseModel):
    due: date
    title: str = Field(min_length=3, max_length=240)
    owner: Literal["reviewer", "owner"]
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")


def confirm(user, token, body):
    with database(True) as db:
        run = db.execute(
            "SELECT * FROM runs WHERE token=? AND account=? AND record IS NOT NULL",
            (token, user),
        ).fetchone()
        if not run:
            raise HTTPException(404, "Proposal unavailable.")
        c = get(db, run["record"], user)
        p = json.loads(run["proposal"])
        if (
            run["consumed"]
            or run["rev"] != c["rev"]
            or time.time() - run["created"] > 900
            or p["policy"] != policy(db)["version"]
        ):
            raise HTTPException(409, "This proposal is no longer current. Run again.")
        if body.due < date.today():
            raise HTTPException(422, "Choose today or a future due date.")
        db.execute("UPDATE runs SET consumed=1 WHERE token=?", (token,))
        db.execute(
            "INSERT INTO tasks VALUES(?,?,?,?,?,?,?,?,0)",
            (
                secrets.token_hex(16),
                c["id"],
                p["version"],
                c[body.owner],
                str(body.due),
                body.title,
                p["page"],
                p["section"],
            ),
        )
        event(
            db,
            c["id"],
            user,
            "Confirmed agent task",
            f"{body.title} · {c[body.owner]} · {body.due} · v{p['version']} p.{p['page']} §{p['section']}",
        )
    return {"saved": True}


def tasks(db, user):
    if user not in ("owner", "legal"):
        return []
    ids = [c["id"] for c in visible(db, user)]
    return [
        dict(r)
        for r in db.execute(
            """SELECT t.*,c.quote FROM tasks t JOIN chunks c ON
      t.record=c.id AND t.version=c.version AND t.page=c.page AND t.section=c.section
      WHERE t.record IN (SELECT value FROM json_each(?)) ORDER BY done,due""",
            (json.dumps(ids),),
        )
    ]


def complete(user, key):
    with database(True) as db:
        r = db.execute("SELECT * FROM tasks WHERE key=? AND done=0", (key,)).fetchone()
        if not r:
            raise HTTPException(404, "Task unavailable.")
        get(db, r["record"], user)
        db.execute("UPDATE tasks SET done=1 WHERE key=?", (key,))
        event(db, r["record"], user, "Completed task", r["title"])
    return {"done": True}
