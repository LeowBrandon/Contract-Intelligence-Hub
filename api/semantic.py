"""Local MiniLM encoder. Model and tokenizer are data assets, never downloaded at runtime."""

import hashlib
from pathlib import Path
import threading
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

ort.disable_telemetry_events()
ort.set_default_logger_severity(3)
MODEL = "MiniLM-L6-v2"
ASSETS = Path(__file__).resolve().parents[1] / "node_modules/@maycombhq/embed-model"
PINS = {
    "model.onnx": "759c3cd2b7fe7e93933ad23c4c9181b7396442a2ed746ec7c1d46192c469c46e",
    "tokenizer.json": "da0e79933b9ed51798a3ae27893d3c5fa4a201126cef75586296df9b4d2c62a0",
}
_lock = threading.Lock()
_session = None
_tokenizer = None


def load():
    global _session, _tokenizer
    with _lock:
        if _session is not None:
            return _session, _tokenizer
        for name, expected in PINS.items():
            path = ASSETS / name
            if (
                not path.exists()
                or hashlib.sha256(path.read_bytes()).hexdigest() != expected
            ):
                raise RuntimeError(
                    f"Missing or invalid {name}. Run npm ci before starting the API."
                )
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 2
        opts.inter_op_num_threads = 1
        opts.add_session_config_entry("session.intra_op.allow_spinning", "0")
        _tokenizer = Tokenizer.from_file(str(ASSETS / "tokenizer.json"))
        _tokenizer.enable_truncation(max_length=256)
        _tokenizer.enable_padding()
        _session = ort.InferenceSession(
            str(ASSETS / "model.onnx"), opts, providers=["CPUExecutionProvider"]
        )
        return _session, _tokenizer


def encode(texts):
    encoder, tok = load()
    matrix = np.empty((len(texts), 384), dtype=np.float32)
    order = sorted(range(len(texts)), key=lambda i: len(texts[i]))
    for start in range(0, len(order), 24):
        ids = order[start : start + 24]
        items = tok.encode_batch([texts[i] for i in ids])
        mask = np.array([i.attention_mask for i in items], dtype=np.int64)
        hidden = encoder.run(
            None,
            {
                "input_ids": np.array([i.ids for i in items], dtype=np.int64),
                "attention_mask": mask,
                "token_type_ids": np.zeros_like(mask),
            },
        )[0]
        pooled = (hidden * mask[:, :, None].astype("f")).sum(axis=1)
        matrix[ids] = pooled / np.maximum(
            np.linalg.norm(pooled, axis=1, keepdims=True), 1e-9
        )
    return matrix


def prepare(segments):
    unique = list(dict.fromkeys(p["quote"] for p in segments))
    embeddings = {s: v.astype("<f2").tobytes() for s, v in zip(unique, encode(unique))}
    return [embeddings[p["quote"]] for p in segments]


def index(db):
    """Backfill existing records once. Deduplicate equal sample passages in each batch."""
    db.execute(
        "CREATE TABLE IF NOT EXISTS embeddings(id,version,page,section,vec BLOB, PRIMARY KEY(id,version,page,section))"
    )
    while True:
        rows = db.execute("""SELECT c.* FROM chunks c LEFT JOIN embeddings e
          USING(id,version,page,section) WHERE e.id IS NULL LIMIT 2048""").fetchall()
        if not rows:
            break
        db.executemany(
            "INSERT INTO embeddings VALUES (?,?,?,?,?)",
            [
                (r["id"], r["version"], r["page"], r["section"], vec)
                for r, vec in zip(rows, prepare(rows))
            ],
        )


def search(db, records, query):
    """Only authorized IDs and current versions participate in similarity or ranking."""
    import json

    if not records:
        return []
    result = []
    cursor = db.execute(
        """SELECT c.id,c.page,c.section,c.quote,e.vec
    FROM chunks c JOIN embeddings e USING(id,version,page,section)
    JOIN records r ON c.id=r.id AND c.version=json_extract(r.data,'$.version')
    WHERE c.id IN (SELECT value FROM json_each(?)) ORDER BY c.rowid""",
        (json.dumps([c["id"] for c in records]),),
    )
    while rows := cursor.fetchmany(512):
        matrix = (
            np.frombuffer(b"".join(r["vec"] for r in rows), dtype="<f2")
            .reshape(-1, 384)
            .astype("f")
        )
        scores = np.einsum("ij,j->i", matrix, query)
        result.extend(
            dict(
                id=r["id"],
                page=r["page"],
                section=r["section"],
                quote=r["quote"],
                semantic=float(score),
            )
            for r, score in zip(rows, scores)
        )
    return result
