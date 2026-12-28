"""Diagnostic du poste et des fichiers livrés, sans SSH ni accès au profil.

Utilisation depuis le dossier extrait : python3 diagnostic.py
Un code de sortie nul indique que le client portable peut être lancé.
Le résultat ne préjuge pas des droits SSH ou des prérequis du serveur.
"""

from languages import tr
import hashlib
import json
from pathlib import Path
import shutil
import sys

BASE = Path(__file__).resolve().parent


def controles(racine=BASE):
    """Sépare les dépendances de la démo des outils nécessaires à la connexion."""
    yield tr("Python 3.10 ou plus récent"), sys.version_info >= (3, 10), True
    try:
        import tkinter

        tk_ok = bool(tkinter.TclVersion)
    except ImportError:
        tk_ok = False
    yield tr("Tk pour les formulaires et la démo"), tk_ok, True
    yield tr("OpenSSH pour se connecter à un serveur"), bool(shutil.which("ssh")), False
    try:
        import gi

        gi.require_version("Gtk", "3.0")
        from gi.repository import Gtk

        gtk_ok = Gtk.get_major_version() == 3
    except (ImportError, ValueError):
        gtk_ok = False
    yield tr("GTK 3 pour le bureau Linux"), gtk_ok, False
    for fichier in (
        "languages.py",
        "english.json",
        "client.py",
        "fields.py",
        "portable.py",
        "remote.py",
        "discovery.py",
        "updates.py",
        "modules.py",
        "assistance.py",
        "theme.py",
        "explorer.py",
        "update_window.py",
        "release.json",
        "LICENCE-FR.md",
    ):
        yield fichier, (racine / fichier).is_file(), True
    try:
        data = (racine / "schema.json").read_bytes()
        versions = json.loads((racine / "versions.json").read_bytes())
        ref = max(versions, key=lambda v: tuple(map(int, v.split("."))))
        correct = hashlib.sha256(data).hexdigest() == versions[ref]["sha256"]
    except (ValueError, OSError, KeyError, TypeError):
        correct = False
    yield tr("Cohérence du schéma et du catalogue"), correct, True


def main():
    """Donne un bilan sans imprimer de chemin personnel ou de donnée de serveur."""
    bloquant = False
    for nom, ok, obligatoire in controles():
        bloquant |= obligatoire and not ok
        etat = "OK" if ok else tr("À corriger") if obligatoire else tr("Absent")
        print(f"{etat:12} {nom}")
    print(
        tr("Consultez le guide d’installation.")
        if bloquant
        else tr("Démo disponible avec python3 portable.py depuis un bureau graphique.")
    )
    return int(bloquant)


if __name__ == "__main__":
    raise SystemExit(main())
