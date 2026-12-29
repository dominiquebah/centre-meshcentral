"""Parcours de bureau hors ligne à lancer explicitement sous Xvfb.

Ce script n’importe les bibliothèques graphiques que dans main. La découverte
des tests unitaires reste possible sur un serveur sans session graphique.
"""

import os
import tempfile
from pathlib import Path


def main():
    """Simule un poste neuf et valide les écrans sans lire de profil personnel."""
    with tempfile.TemporaryDirectory() as home:
        os.environ.update(HOME=home, CENTRE_MESH_DEMO="1")
        from languages import LANG, tr
        import portable, assistance, explorer, app, fields
        import tkinter as tk
        from unittest.mock import patch
        from update_window import UpdateWindow

        with patch(
            "client.subprocess.run", side_effect=AssertionError("SSH interdit en démo")
        ):
            root = tk.Tk()
            zoom = float(os.getenv("CENTRE_TEST_ZOOM", "1"))
            root.tk.call("tk", "scaling", zoom * 96 / 72)
            erreurs = []
            root.report_callback_exception = lambda t, e, tb: erreurs.append(e)
            manager = portable.Manager(root)
            assert not manager.names.get()
            console = portable.Console(root, None, "Démo")
            root.after(420, root.quit)
            root.mainloop()
            assert len(console.table.get_children()) == len(fields.fields)
            console.query.set("quality" if LANG == "en" else "qualite")
            assert "s.allowHighQualityDesktop" in console.table.get_children()
            console.pending = {"d.nightMode": 1}
            with patch.object(portable.messagebox, "showinfo") as info:
                console.apply()
                info.assert_called_once()
            # régression : une valeur hors liste ne doit pas préparer de suppression
            console.query.set("")
            console.pending = {}
            console.d["values"]["s.cookieIpCheck"] = False
            console.d["available"] = ["s.cookieIpCheck"]
            console.draw()
            console.table.selection_set("s.cookieIpCheck")
            with patch.object(portable.messagebox, "showinfo") as info:
                console.edit()
                info.assert_called_once()
            assert not console.pending
            assistance.show(tk.Toplevel(root))
            UpdateWindow(tk.Toplevel(root))
            catalogue = explorer.Explorer(tk.Toplevel(root))
            catalogue.query.set("quality" if LANG == "en" else "qualite")
            assert any(
                row[0] == "settings.allowHighQualityDesktop"
                for row in catalogue.visible
            )
            root.update()
            # La zone défilante doit contenir la hauteur totale du formulaire.
            for fenetre in [root] + [
                x for x in root.winfo_children() if isinstance(x, tk.Toplevel)
            ]:
                vue = next(
                    x for x in fenetre.winfo_children() if isinstance(x, tk.Canvas)
                )
                panneau = vue.winfo_children()[0]
                for taille in ("560x420", "960x610"):
                    fenetre.geometry(taille)
                    root.update()
                    assert panneau.winfo_height() >= panneau.winfo_reqheight(), (
                        fenetre.title()
                    )
                    if panneau.winfo_height() > vue.winfo_height():
                        vue.yview_moveto(1)
                        root.update()
                        assert vue.yview()[1] >= 0.999
                        vue.yview_moveto(0)
            assert not erreurs, erreurs
            root.destroy()
            with patch.object(app.Window, "fetch", lambda *a, **kw: None):
                w = app.Window(None)
                d = app.request()
                d["values"]["d.notificationMessages.Title"] = "  Essai  "
                w.receive(d, {})
                assert not w.pending
                w.search.set_text("quality" if LANG == "en" else "qualite")
                assert w.cards["s.allowHighQualityDesktop"].get_visible()
                w.widgets["s.agentPong"][0].set_text("80")

                # Laisser GTK terminer le dessin avant de lire les dimensions.
                def attendre():
                    boucle = app.GLib.MainLoop()
                    app.GLib.timeout_add(125, boucle.quit)
                    boucle.run()

                attendre()
                brouillon = w.pending.copy()
                assert brouillon
                for largeur, hauteur in [
                    (984, 650),
                    (720, 540),
                    (520, 390),
                    (1100, 710),
                ]:
                    w.resize(largeur, hauteur)
                    attendre()
                    assert w.get_size()[1] <= hauteur, w.get_size()
                    assert w.scroll.get_allocated_height() > 100
                    assert w.apply.get_mapped()
                    if w.compact:
                        w.menu_button.clicked()
                        attendre()
                        assert w.sidebar.get_mapped()
                        w.navigate(w.group)
                        attendre()
                        assert w.menu_button.get_mapped()
                    assert w.pending == brouillon
                with patch.object(w, "dialog") as dialog:
                    w.review()
                    assert dialog.call_args.args[0] == tr("Simulation locale")
                w.fill(w.values)
                assert not w.pending
                w.destroy()
        assert not (Path(home) / ".config/centre-mesh/server.json").exists()
        print("Deux interfaces, recherche, démo et outils annexes validés sans SSH.")


if __name__ == "__main__":
    main()
