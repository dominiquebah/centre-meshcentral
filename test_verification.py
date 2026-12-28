from languages import LANG

"""Contrôles des transactions sur des fichiers temporaires, sans réseau."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import client
import remote


class Verification(unittest.TestCase):
    def test_target(self):
        text = client.target_summary(
            {"host": "mesh.example.org"},
            {"version": "1.3.3", "detail": {"target": "lab", "domain": "test"}},
            {"s.browserPing": 30, "d.siteStyle": 1},
        )
        self.assertIn("lab", text)
        self.assertIn("Domain test : 1" if LANG == "en" else "Domaine test : 1", text)
        self.assertIn(
            "All domains: 1" if LANG == "en" else "Tous les domaines : 1", text
        )

    def test_invalid(self):
        with patch("client.subprocess.run") as ssh:
            for changes in [{"d.siteStyle": 9}, {"d.notificationMessages.Title": 2}]:
                self.assertIn("error", client.request({}, changes=changes))
            ssh.assert_not_called()

    def test_concurrent_restart(self):
        for success in [True, False]:
            with tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                path = root / "config.json"

                def external(value):
                    data = {"settings": {"agentPong": value}, "domains": {"": {}}}
                    path.write_text(json.dumps(data))
                    return success

                external(60)
                with patch.multiple(
                    remote,
                    P=path,
                    B=root / "copies",
                    VERSION="1.3.2",
                    healthy=lambda: True,
                    restart=lambda: external(88),
                ):
                    q = dict(keys=["s.agentPong"])
                    result = remote.main(
                        dict(
                            q, hash=remote.main(q)["hash"], changes={"s.agentPong": 45}
                        )
                    )
                    self.assertIn("error", result)
                    self.assertEqual(remote.main(q)["values"]["s.agentPong"], 88)
