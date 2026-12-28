from languages import tr

"""Tests isolés des manifestes, du catalogue hors ligne et des deux clients."""

import json, tempfile, unittest, csv
from pathlib import Path
from unittest.mock import patch
import modules, explorer, client, fields


class Extensions(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = patch.object(modules, "HOME", Path(tmp.name))
        home.start()
        self.addCleanup(home.stop)
        self.folder = modules.HOME / "extensions"
        self.folder.mkdir()
        self.example = dict(
            api=1,
            id="essai",
            title="Essai",
            help="Essai local",
            fields=["s.sessionTime"],
        )

    def discover(self):
        return modules.discover(
            fields.roots, {x[0] for x in fields.core_fields.values()}
        )

    def test_isolation(self):
        for i, bad in enumerate(
            [
                {"api": 2},
                {"fields": ["unknown"]},
                {"fields": ["s.sessionTime"] * 2},
                {"run": "false"},
                {"id": "../x"},
            ]
        ):
            (self.folder / f"bad{i}.json").write_text(
                json.dumps({**self.example, **bad})
            )
        self.assertEqual(sum(bool(x["error"]) for x in self.discover()), 5)
        self.assertEqual(sum(x["enabled"] for x in self.discover()), 5)

    def test_toggle(self):
        (self.folder / "ok.json").write_text(json.dumps(self.example))
        self.assertFalse(self.discover()[-1]["enabled"])
        modules.toggle("essai", True)
        self.assertTrue(self.discover()[-1]["enabled"])
        modules.toggle("essai", False)
        self.assertFalse(self.discover()[-1]["enabled"])

    def test_conflict(self):
        (self.folder / "test.json").write_text(
            json.dumps(dict(self.example, fields=["d.siteStyle"]))
        )
        modules.toggle("essai", True)
        self.assertTrue(self.discover()[-1]["error"])
        modules.toggle("apparence", False)
        self.assertTrue(self.discover()[-1]["enabled"])

    def test_inventory(self):
        rows = list(explorer.rows())
        self.assertEqual(len(set(x[0] for x in rows)), 866)
        self.assertEqual(sum(r[3] == tr("Propriété") for r in rows), 807)
        self.assertEqual(
            sum(r[2] not in (tr("Référence"), tr("Disponible")) for r in rows),
            len(fields.fields),
        )
        out = self.folder / "export.csv"
        explorer.export(out, rows)
        with out.open(encoding="utf-8-sig") as f:
            self.assertEqual(len(list(csv.reader(f, delimiter=";"))), 867)

    def test_controls(self):
        for pending in [
            {"d.siteStyle": 4},
            {"d.scrollToTop": 1},
            {"s.browserPing": 5, "s.browserPong": 10},
            {"d.limits.MaxDevices": -5},
        ]:
            with self.assertRaises(ValueError):
                client.check({}, pending)
        client.check({}, {"d.nightMode": 0, "d.limits.MaxDevices": 100})
