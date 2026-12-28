"""Crée l’aperçu du README sans charger le profil privé."""

import os


def main():
    """Génère la capture en mode démo dans un environnement graphique."""
    os.environ["CENTRE_MESH_DEMO"] = "1"
    import app

    app.G.Settings.get_default().set_property("gtk-enable-tooltips", False)
    w = app.Window(None)

    def capture():
        """Enregistre la fenêtre de démonstration et quitte GTK."""
        a, b = w.get_window().get_width(), w.get_window().get_height()
        app.Gdk.pixbuf_get_from_window(w.get_window(), 0, 0, a, b).savev(
            "apercu.png", "png", [], []
        )
        app.G.main_quit()

    app.GLib.timeout_add(320, capture)
    app.G.main()


if __name__ == "__main__":
    main()
