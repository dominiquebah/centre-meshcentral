"""Tests hors ligne dans un profil temporaire. Aucun accès au VPS."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import updates as u


class Updates(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = patch.object(u, "HOME", Path(tmp.name))
        home.start()
        self.addCleanup(home.stop)

    def future(self):
        schema = json.loads((u.BASE / "schema.json").read_bytes())
        settings = schema["properties"]["settings"]["properties"]
        settings["newOption"] = {"type": "boolean"}
        settings["agentPing"]["minimum"] = 99
        del settings["agentPong"]
        with patch.object(u, "download", return_value=json.dumps(schema).encode()):
            return u.inspect_schema("v1.3.4")

    def test_change_and_rollback(self):
        report = self.future()
        self.assertIn("s.agentPing", report["changed"])
        self.assertIn("s.agentPong", report["removed"])
        self.assertIn("s.newOption", report["added"])
        self.assertEqual(set(report["exclude"]), {"s.agentPing", "s.agentPong"})
        u.activate(report)
        self.assertIn("1.3.4", u.catalog())
        self.assertNotIn("s.newOption", u.fields)
        self.assertEqual(u.catalog()["1.3.2"], u.INCLUDED["1.3.2"])
        u.restore()
        self.assertEqual(u.catalog(), u.INCLUDED)
        u.restore()
        self.assertIn("1.3.4", u.catalog())

    def test_bad_cache(self):
        r = self.future()
        u.activate(r)
        (u.HOME / (r["digest"] + ".json")).write_bytes(b"bad")
        self.assertNotIn("1.3.4", u.catalog())

    def test_reject(self):
        for tag in ["main", "1.3.4-rc1", "../1.3.4"]:
            with self.assertRaises(ValueError):
                u.version(tag)
        with self.assertRaises(ValueError):
            u.repository("https://example.com/my/repo")
        with patch.object(u, "download", return_value=b"{}"):
            with self.assertRaises(ValueError):
                u.inspect_schema("1.3.3")
        with self.assertRaises(ValueError):
            u.restore()

    def test_preferences(self):
        u.store("preferences.json", dict(auto=False, repo="owner/repo"))
        with patch.object(u, "latest", return_value="v1.3.4") as latest:
            self.assertEqual(u.check(), {})
            latest.assert_not_called()
            self.assertEqual(u.check(True)["app"], "v1.3.4")
            u.store("preferences.json", dict(auto=True, repo="owner/repo"))
            self.assertTrue(u.notice())
            self.assertEqual(latest.call_count, 2)

    def test_offline(self):
        with patch.object(u, "download", side_effect=OSError):
            self.assertFalse(u.notice())
            self.assertEqual(u.catalog(), u.INCLUDED)


if __name__ == "__main__":
    unittest.main()
