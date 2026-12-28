"""Construit et vérifie l’archive publique à partir d’une liste fermée de fichiers.

Lancer ce script dans une copie propre, après les tests et la relecture du
contenu. Il ne consulte pas de compte GitHub et ne publie rien. Les profils,
les sauvegardes et les fichiers ajoutés par erreur ne sont pas collectés.
"""

from pathlib import Path
import hashlib
import json
import os
import tempfile
import zipfile

BASE = Path(__file__).resolve().parent
FILES = """
.gitignore languages.py english.json README.en.md EXTENSIONS.en.md docs/START.md docs/DEBUTER.md docs/REFERENCE.en.md docs/english.png README.md CONTRIBUTING.md EXTENSIONS.md LICENSE LICENCE-FR.md LICENSE-MeshCentral
apercu.png icon.svg Windows.cmd macOS.command
docs/ARCHITECTURE.md docs/VERIFICATIONS.md docs/aide.png docs/catalogue.png docs/connexion.png
app.py assistance.py capture.py catalogue.py client.py diagnostic.py discovery.py distribution.py
explorer.py fields.py installer.py modules.py portable.py remote.py theme.py update_window.py updates.py
test_distribution.py test_extensions.py test_interfaces.py test_portage.py test_updates.py test_verification.py tests.py
exemple-session.json release.json schema.json server.example.json versions.json
extensions/apparence.json extensions/delais.json extensions/flux.json extensions/parc.json extensions/quotas.json
""".split()


def read_source(name):
    """Refuse les liens, les fichiers hors projet et les exemples personnalisés."""
    path = BASE / name
    if path.resolve() != path or not path.is_file():
        raise ValueError(f"Fichier manquant ou lien symbolique · {name}")
    data = path.read_bytes()
    if name.endswith(".json"):
        obj = json.loads(data)
        if name == "server.example.json" and (
            obj.get("host") != "mesh.example.org" or obj.get("ssh") != "mon-vps"
        ):
            raise ValueError("Le profil exemple doit rester fictif.")
    if name.endswith(".py"):
        compile(data, name, "exec")
    if (
        name.endswith((".md", ".json", ".py"))
        and b"BEGIN OPENSSH PRIVATE " + b"KEY-----" in data
    ):
        raise ValueError(f"Clé détectée dans {name}")
    return data


def build():
    """Crée une archive déterministe et remplace l’ancienne après vérification."""
    if len(set(FILES)) != len(FILES):
        raise ValueError("Le manifeste contient un doublon.")
    dest = BASE / "Centre-MeshCentral-GitHub.zip"
    with tempfile.TemporaryDirectory(dir=BASE) as folder:
        tmp = Path(folder) / dest.name
        with zipfile.ZipFile(tmp, "w") as archive:
            for name in sorted(FILES):
                entry = zipfile.ZipInfo(name, date_time=(2026, 12, 28, 0, 0, 0))
                entry.create_system = 3
                entry.external_attr = (
                    0o100755 if name == "macOS.command" else 0o100644
                ) << 16
                archive.writestr(
                    entry, read_source(name), compress_type=zipfile.ZIP_DEFLATED
                )
        with zipfile.ZipFile(tmp) as archive:
            if archive.testzip() or any(
                archive.read(name) != read_source(name) for name in FILES
            ):
                raise ValueError("La vérification de l’archive a échoué.")
        digest = hashlib.sha256(tmp.read_bytes()).hexdigest()
        checksum = tmp.with_suffix(".zip.sha256")
        checksum.write_text(f"{digest}  {dest.name}\n", encoding="ascii")
        os.replace(tmp, dest)
        os.replace(checksum, dest.with_suffix(".zip.sha256"))
    print(f"{dest.name} · {len(FILES)} fichiers · {digest}")


if __name__ == "__main__":
    build()
