"""Crée le lanceur local et ajoute le favori GNOME sans écraser les autres."""

from pathlib import Path
import subprocess, shutil, time
from gi.repository import Gio


def main():
    """Installe le lanceur du compte courant et vérifie la liste des favoris."""
    base = Path(__file__).resolve().parent
    name = "fr.dominiquebah.CentreMesh.desktop"
    target = Path.home() / ".local/share/applications" / name
    target.parent.mkdir(exist_ok=True, parents=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    if target.exists():
        shutil.copy2(target, str(target) + ".bak-" + stamp)
    from textwrap import dedent

    target.write_text(
        dedent(f"""\
    [Desktop Entry]
    Type=Application
    Name=Centre de contrôle MeshCentral
    Name[en]=MeshCentral Control Center
    Comment[en]=Manage MeshCentral settings and server profiles
    Comment=Gérer les paramètres MeshCentral et les profils de serveurs
    Keywords=MeshCentral;Administration;Télémaintenance;Dominique BAH;
    Exec=/usr/bin/python3 "{base}/app.py"
    Icon={base}/icon.svg
    StartupWMClass=fr.dominiquebah.CentreMesh
    Terminal=false
    Categories=Network;
    """),
        encoding="utf-8",
    )
    if shutil.which("desktop-file-validate"):
        subprocess.run(["desktop-file-validate", target], check=True)
    if Gio.SettingsSchemaSource.get_default().lookup("org.gnome.shell", True):
        settings = Gio.Settings.new("org.gnome.shell")
        old = settings.get_strv("favorite-apps")
        if name not in old:
            folder = Path.home() / ".config/centre-mesh"
            folder.mkdir(parents=True, exist_ok=True)
            (folder / ("dock.bak-" + stamp)).write_text(str(old))
            if not settings.set_strv("favorite-apps", old + [name]):
                raise RuntimeError("Écriture du dock impossible")
            Gio.Settings.sync()
            assert settings.get_strv("favorite-apps") == old + [name]
    print(target)


if __name__ == "__main__":
    main()
