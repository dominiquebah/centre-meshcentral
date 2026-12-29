from languages import LANG

"""Contrôles hors ligne du contrat utilisateur, des sauvegardes et du transport.

Les tests ne dépendent ni d’un profil existant ni d’une installation MeshCentral.
Toutes les écritures concernent un dossier temporaire détruit à la fin du test.
"""

import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import client
import remote


class Profil(unittest.TestCase):
    def setUp(self):
        self.base = dict(ssh="serveur", host="mesh.example.org", port=4430)

    def test_aucun_ordre_dans_le_profil(self):
        with patch("client.subprocess.run") as ssh:
            for k in ("changes", "hash", "preview", "keys", "password", "catalogue"):
                with self.subTest(k=k), self.assertRaises(ValueError):
                    client.request(dict(self.base, **{k: "refus"}))
            ssh.assert_not_called()

    def test_ports_et_protocole(self):
        for v in (0, -1, 65536, False, "", None, "4.5"):
            with self.subTest(port=v), self.assertRaises(ValueError):
                client.validate(dict(self.base, port=v))
        for bad in (
            dict(protocol="file"),
            dict(ssh="-V"),
            dict(host="a..b"),
            dict(path="x"),
            dict(mode="test"),
        ):
            with self.assertRaises(ValueError):
                client.validate({**self.base, **bad})
        self.assertEqual(client.validate(dict(self.base, port="8443"))["port"], 8443)

    def test_donnees_ssh(self):
        response = subprocess.CompletedProcess([], 0, b'{"error":"Test"}')
        with patch("client.subprocess.run", return_value=response) as ssh:
            client.request(
                self.base,
                changes={"d.notificationMessages.Title": "Réunion à 10 h"},
                hash="essai",
            )
            arguments = ssh.call_args.args[0]
            self.assertNotIn("Réunion à 10 h", " ".join(arguments))
            self.assertIn("-oStrictHostKeyChecking=yes", arguments)
            self.assertEqual(json.loads(ssh.call_args.kwargs["input"])["hash"], "essai")

    def test_diagnostic(self):
        for failure, word in [
            (FileNotFoundError(), "OpenSSH"),
            (
                subprocess.TimeoutExpired("ssh", 65),
                "Timed out" if LANG == "en" else "Délai",
            ),
        ]:
            with patch("client.subprocess.run", side_effect=failure):
                self.assertIn(word, client.request(self.base)["error"])
        with patch(
            "client.subprocess.run",
            return_value=subprocess.CompletedProcess([], 0, b"not-json"),
        ):
            self.assertIn(
                "Invalid SSH" if LANG == "en" else "illisible",
                client.request(self.base)["error"],
            )

    def test_reponse_incomplete(self):
        resultat = dict(values={}, version="1.3.2", available=[], hash="abc",
                        ok=True, known=True, history=[], detail={}, preview=None,
                        ignored=[])

        def lire(obj):
            retour = subprocess.CompletedProcess([], 0, json.dumps(obj).encode())
            with patch("client.subprocess.run", return_value=retour):
                return client.request(self.base)

        self.assertEqual(lire(resultat), resultat)
        for cle in resultat:
            incomplet = resultat.copy()
            del incomplet[cle]
            with self.subTest(cle=cle):
                self.assertIn("error", lire(incomplet))
        for anomalie in (dict(values=[]), dict(ok="non"), dict(history=[1]),
                         dict(preview=False), dict(error=None)):
            self.assertTrue(lire({**resultat, **anomalie})["error"])

    def test_recherche(self):
        self.assertTrue(client.matches("ecran   delai", "Délai de l’écran"))
        self.assertFalse(client.matches("écran système", "Délai de l’écran"))

    def test_demo_sans_ssh(self):
        with patch("client.subprocess.run") as ssh:
            self.assertTrue(client.request()["ok"])
            self.assertIn("error", client.request(None, changes={"d.nightMode": 2}))
            ssh.assert_not_called()


class Copies(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        d = Path(folder.name)
        mock = patch.multiple(
            remote,
            P=d / "config.json",
            B=d / "copies",
            DOMAIN="agence",
            VERSION="1.3.2",
            healthy=lambda: True,
            restart=lambda: True,
        )
        mock.start()
        self.addCleanup(mock.stop)
        self.initial = {"settings": {}, "domains": {"": {}, "agence": {"nightMode": 0}}}
        remote.P.write_bytes(json.dumps(self.initial).encode())
        self.q = {"keys": ["d.nightMode"]}

    def test_isolement_domaines(self):
        d = remote.main(self.q)
        after = remote.main(dict(self.q, hash=d["hash"], changes={"d.nightMode": 2}))
        self.assertEqual(json.loads(remote.P.read_bytes())["domains"][""], {})
        self.assertEqual(after["values"]["d.nightMode"], 2)
        copie = remote.B / after["history"][0]
        self.assertEqual(json.loads(copie.read_bytes()), self.initial)
        self.assertEqual(copie.stat().st_mode & 0o777, 0o600)
        self.assertEqual(
            remote.main(dict(self.q, preview=copie.name))["preview"], d["values"]
        )

    def test_sauvegarde_expiree(self):
        self.assertIn(
            "error", remote.main(dict(self.q, preview="20260101-000000.json"))
        )
        remote.B.mkdir()
        (remote.B / "20260101-000000.json").symlink_to(remote.P)
        self.assertEqual(remote.main(self.q)["history"], [])

    def test_pas_de_residu_apres_erreur(self):
        with (
            patch("remote.os.fchown", side_effect=PermissionError),
            self.assertRaises(PermissionError),
        ):
            remote.write(b"{}")
        self.assertEqual(list(remote.P.parent.iterdir()), [remote.P])
        self.assertEqual(json.loads(remote.P.read_bytes()), self.initial)

    def test_sauvegarde_interrompue(self):
        original = remote.P.read_bytes()
        demande = dict(self.q, hash=remote.main(self.q)["hash"], changes={"d.nightMode": 2})

        def panne(fd):
            self.assertEqual(remote.snapshots(), [])
            raise OSError("Disque plein")

        with patch("remote.os.fsync", side_effect=panne), self.assertRaises(OSError):
            remote.main(demande)
        self.assertEqual(remote.P.read_bytes(), original)
        self.assertEqual(list(remote.B.iterdir()), [])

    def test_collision_sans_ecrasement(self):
        with (
            patch(
                "remote.time.strftime",
                side_effect=["20261228-100000", "20261228-100000", "20261228-100001"],
            ),
            patch("remote.time.sleep"),
        ):
            remote.backup(b"premiere")
            remote.backup(b"seconde")
        self.assertEqual(
            [p.read_bytes() for p in remote.snapshots()], [b"seconde", b"premiere"]
        )

    def test_version_inconnue(self):
        with patch.object(remote, "VERSION", "99.0.0"):
            d = remote.main(self.q)
            self.assertFalse(d["known"])
            self.assertIn(
                "error",
                remote.main(dict(self.q, hash=d["hash"], changes={"d.nightMode": 1})),
            )
            self.assertFalse(remote.B.exists())

    def test_cles_dupliquees(self):
        for raw in [
            b'{"settings":{},"settings":{},"domains":{"agence":{}}}',
            b'{"settings":{},"domains":{"agence":{"nightMode":1,"NightMode":2}}}',
        ]:
            remote.P.write_bytes(raw)
            with self.assertRaises(ValueError):
                remote.main(self.q)
            self.assertEqual(remote.P.read_bytes(), raw)
            self.assertFalse(remote.B.exists())

    def test_section_booleenne_refusee(self):
        """Un enfant de section booléenne est indisponible et non inscriptible."""
        remote.P.write_text(json.dumps({
            "settings": {"autoBackup": False, "agentPong": 60},
            "domains": {"agence": {}},
        }))
        q = dict(keys=["s.autoBackup.backupHour", "s.agentPong"])
        d = remote.main(q)
        self.assertNotIn("s.autoBackup.backupHour", d["available"])
        self.assertEqual(d["values"].get("s.agentPong"), 60)
        with self.assertRaises(ValueError):
            remote.main(dict(q, hash=d["hash"], changes={"s.autoBackup.backupHour": 3}))
        self.assertEqual(
            json.loads(remote.P.read_text())["settings"],
            {"autoBackup": False, "agentPong": 60},
        )

    def test_preview_parametres_incompatibles(self):
        """La prévisualisation écarte les enfants de sections désormais booléennes."""
        remote.P.write_text(json.dumps({
            "settings": {"autoBackup": False, "agentPong": 60},
            "domains": {"agence": {}},
        }))
        q = dict(keys=["s.autoBackup.backupHour", "s.agentPong"])
        remote.B.mkdir(parents=True, exist_ok=True)
        copie = remote.B / "20261229-000001.json"
        copie.write_text(json.dumps({
            "settings": {"autoBackup": {"backupHour": 3}, "agentPong": 80},
            "domains": {"agence": {}},
        }))
        result = remote.main(dict(q, preview=copie.name))
        self.assertEqual(result["preview"], {"s.agentPong": 80})
        self.assertIn("s.autoBackup.backupHour", result["ignored"])

    def test_preview_champ_exclu_version(self):
        """Un champ exclu par la version actuelle est signalé dans ignored."""
        remote.P.write_text(json.dumps({
            "settings": {"agentPong": 60},
            "domains": {"agence": {}},
        }))
        q = dict(keys=["s.agentPong"])
        remote.B.mkdir(parents=True, exist_ok=True)
        copie = remote.B / "20261229-000002.json"
        copie.write_text(json.dumps({
            "settings": {"agentPong": 80},
            "domains": {"agence": {}},
        }))
        with patch.object(remote, "CAT", {"1.3.2": {"exclude": ["s.agentPong"]}}):
            result = remote.main(dict(q, preview=copie.name))
            self.assertEqual(result["preview"], {})
            self.assertIn("s.agentPong", result["ignored"])
