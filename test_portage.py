"""Contrôles du catalogue, des profils et du routage Docker, sans serveur."""

import hashlib, json, tempfile, unittest
from unittest.mock import patch
from pathlib import Path
import client, discovery, modules, fields


class Portage(unittest.TestCase):
    def test_versions(self):
        self.assertEqual(len(fields.core_fields), 71)
        self.assertEqual(
            hashlib.sha256((client.base / "schema.json").read_bytes()).hexdigest(),
            client.catalogue["1.3.3"]["sha256"],
        )
        self.assertEqual(len(client.catalogue["1.3.2"]["exclude"]), 4)
        self.assertFalse(client.catalogue["1.3.3"]["exclude"])
        for v in client.catalogue.values():
            self.assertTrue(
                set(v["exclude"]) <= fields.core_fields.keys() | modules.OPTIONS.keys()
            )

    def test_ios(self):
        for v in [14, 301]:
            with self.assertRaises(ValueError):
                client.check({}, {"s.iosDesktopHoldSeconds": v})
        client.check({}, {"s.iosDesktopHoldSeconds": 60})

    def test_profils(self):
        with (
            tempfile.TemporaryDirectory() as d,
            patch.object(client, "directory", Path(d)),
        ):
            c = json.loads(
                (client.base / "server.example.json").read_text(encoding="utf-8")
            )
            client.save("Paris", c)
            client.save("Genève", dict(c, public=8443))
            self.assertEqual(client.load("Paris")["public"], 443)
            self.assertEqual(client.load("Genève")["public"], 8443)
            with self.assertRaises(ValueError):
                client.save("../profil", c)

    def test_port_dynamique(self):
        with patch.object(
            discovery,
            "output",
            side_effect=[
                json.dumps({"4430/tcp": [dict(HostIp="127.0.0.1", HostPort=str(x))]})
                for x in [34001, 34002]
            ],
        ):
            self.assertEqual(discovery.docker_port("test", 4430), 34001)
            self.assertEqual(discovery.docker_port("test", 4430), 34002)


if __name__ == "__main__":
    unittest.main()
