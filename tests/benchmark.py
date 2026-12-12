"""Single-client smoke benchmark with synthetic data and no network model."""

import os
import statistics
import tempfile
from time import perf_counter
from unittest.mock import patch
from fastapi.testclient import TestClient
from api.main import app

with (
    tempfile.TemporaryDirectory() as tmp,
    patch.dict(
        os.environ,
        CIH_DB=tmp + "/bench.db",
        CIH_DEMO="1",
        CIH_EMPTY="",
        CIH_OLLAMA_MODEL="",
    ),
    patch("api.main.credentials", {}),
    TestClient(app, headers={"X-Hub": "1"}) as c,
):
    c.post("/api/login", json={"user": "legal"}).raise_for_status()
    reg = lambda: c.get("/api/register")
    assert len(reg().json()["records"]) == 32
    for name, fn in [
        ("Register", reg),
        (
            "Question",
            lambda: c.post(
                "/api/ask",
                json={"question": "What liability cap was agreed with Linear?"},
            ),
        ),
    ]:
        times = []
        for i in range(55):
            a = perf_counter()
            r = fn()
            elapsed = (perf_counter() - a) * 1000
            r.raise_for_status()
            if name == "Question":
                assert "24,000" in r.json()["summary"]
            if i >= 5:
                times.append(elapsed)
        print(
            f"{name} median {statistics.median(times):.2f} ms, p95 {sorted(times)[47]:.2f} ms"
        )
