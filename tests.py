"""Tests isolés. Aucune commande SSH ni opération sur le vrai service."""

import json, tempfile
from pathlib import Path
from unittest.mock import patch
import remote, app
from fields import fields


def test():
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        remote.P = root / "config.json"
        remote.B = root / "copies"
        remote.V = root / "version.json"
        remote.V.write_text('{"version":"1.3.2"}')
        remote.healthy = lambda: True
        remote.restart = lambda: True
        remote.P.write_text(
            '{"settings":{"agentpong":60,"autre":42},"domains":{"":{"consentMessages":{"autoAcceptOnTimeout":true}}}}'
        )
        q = dict(keys=list(fields))
        d = remote.main(q)
        assert d["values"]["s.agentPong"] == 60
        request = dict(
            q, hash=d["hash"], changes={"s.agentPong": 45, "d.desktop.viewonly": True}
        )
        new = remote.main(request)
        assert (
            new["values"]["s.agentPong"] == 45 and new["values"]["d.desktop.viewonly"]
        )
        assert json.loads(remote.P.read_text(encoding="utf-8"))["settings"] == {
            "agentpong": 45,
            "autre": 42,
        }
        assert "error" in remote.main(request)
        assert remote.main(dict(q, preview=new["history"][0]))["preview"] == d["values"]
        before = remote.P.read_bytes()
        with (
            patch.object(remote.time, "strftime", return_value="20261231-111111"),
            patch.object(remote, "restart", side_effect=[False, True]),
        ):
            err = remote.main(dict(q, hash=new["hash"], changes={"s.agentPong": 35}))
            assert "restaurée" in err["error"] and remote.P.read_bytes() == before
        with patch.object(app.Window, "fetch", lambda *a, **kw: None):
            win = app.Window(None)
            win.receive(d, {})
            assert not win.pending
            for g in win.nav:
                win.navigate(g)
            win.search.set_text("Pong")
            assert win.cards["s.agentPong"].get_visible()
            win.widgets["s.agentPong"][0].set_text("80")
            assert win.pending == {"s.agentPong": 80}
            win.fill(d["values"])
            assert not win.pending
            win.widgets["d.consentMessages.autoAcceptOnTimeout"][0].set_active_id(
                "false"
            )
            assert win.pending == {"d.consentMessages.autoAcceptOnTimeout": False}
            win.destroy()
    print(
        "OK · lecture, application, conflit, sauvegarde, restauration, interface et recherche"
    )


if __name__ == "__main__":
    test()
