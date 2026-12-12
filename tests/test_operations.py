import os
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from api.main import app
from api.backup import backup


class Operations(unittest.TestCase):
    def test_backup_restore(self):
        with (
            tempfile.TemporaryDirectory() as folder,
            patch.dict(
                os.environ, CIH_DEMO="1", CIH_EMPTY="", CIH_DB=folder + "/data.db"
            ),
            patch("api.main.credentials", {}),
        ):
            dst = Path(folder) / "snapshot.db"
            with TestClient(app) as client:
                self.assertTrue(client.get("/api/health").json()["ready"])
                self.assertEqual(backup(os.environ["CIH_DB"], dst), 33)
                with self.assertRaises(FileExistsError):
                    backup(os.environ["CIH_DB"], dst)
            with (
                patch.dict(os.environ, CIH_DB=str(dst)),
                TestClient(app, headers={"X-Hub": "1"}) as restored,
            ):
                restored.post("/api/login", json={"user": "legal"}).raise_for_status()
                self.assertEqual(
                    len(restored.get("/api/register").json()["records"]), 32
                )
                r = restored.post(
                    "/api/agent",
                    json={"question": "What liability cap was agreed with Linear?"},
                )
                self.assertIn("24,000", r.json()["summary"])

    def test_pilot_requires_configuration_and_approval(self):
        with (
            tempfile.TemporaryDirectory() as folder,
            patch.dict(os.environ, CIH_DEMO="", CIH_DB=folder + "/new.db"),
            patch("api.main.credentials", {}),
        ):
            with self.assertRaises(RuntimeError):
                with TestClient(app):
                    pass
            with (
                patch("api.main.credentials", {"legal": "test-only-passphrase"}),
                TestClient(app, headers={"X-Hub": "1"}) as c,
            ):
                self.assertFalse(c.get("/api/session").json()["demo"])
                self.assertEqual(
                    c.post("/api/login", json={"user": "legal"}).status_code, 401
                )
                c.post(
                    "/api/login",
                    json={"user": "legal", "password": "test-only-passphrase"},
                ).raise_for_status()
                self.assertFalse(c.get("/api/register").json()["records"])
                draft = {
                    "metadata": '{"party":"Test","title":"Sample","kind":"NDA","owner":"A","unit":"Technology"}',
                    "template": "NDA",
                    "scope": "Pilot test",
                }
                self.assertEqual(c.post("/api/create", data=draft).status_code, 409)
                policy = c.get("/api/register").json()["policy"]
                c.post(
                    "/api/policy", json={**policy, "evidence": "Fictional policy"}
                ).raise_for_status()
                c.post("/api/create", data=draft).raise_for_status()
