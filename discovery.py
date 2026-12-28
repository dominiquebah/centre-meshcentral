"""Résolution de l’installation MeshCentral depuis l’hôte Linux.

Pour systemd, le processus actif fournit le répertoire de travail et les
arguments de lancement. Pour Docker, la configuration est cherchée dans
un dossier monté en écriture et la version est lue dans le conteneur.
Si plusieurs candidats correspondent, l’utilisateur doit choisir la cible.
Chaque argument de commande est transmis séparément, sans interpréteur local.
"""

import subprocess, json, re, shutil
from pathlib import Path


def output(*args):
    """Exécute une commande locale bornée dans le temps et retourne son texte."""
    return subprocess.check_output(
        args, timeout=12, stderr=subprocess.DEVNULL, text=True
    ).strip()


def service(name):
    """Relève le processus principal de l’unité systemd."""
    return output("systemctl", "show", name, "-p", "MainPID", "--value")


def find_target(q):
    """Identifie la cible, les fichiers de configuration et la version du serveur."""
    mode = q.get("mode", "auto")
    name = q.get("target", "")
    if name and not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.@-]*", name):
        raise ValueError("Nom de cible invalide")
    if mode == "auto":
        candidates = []
        if shutil.which("systemctl"):
            try:
                units = output(
                    "systemctl",
                    "list-units",
                    "--no-legend",
                    "--plain",
                    "--state=running",
                    "--type=service",
                    "*meshcentral*.service",
                )
                candidates.extend(
                    ("systemd", line.split()[0])
                    for line in units.splitlines()
                    if line.strip()
                )
            except subprocess.SubprocessError:
                pass
        if shutil.which("docker"):
            try:
                candidates.extend(
                    ("docker", line.split()[0])
                    for line in output(
                        "docker", "ps", "--format", "{{.Names}} {{.Image}}"
                    ).splitlines()
                    if "meshcentral" in line.lower()
                )
            except subprocess.SubprocessError:
                pass
        if len(candidates) != 1:
            raise ValueError(
                "Choisissez le mode et le nom du service ou du conteneur. Détection ambiguë ou aucune cible active."
            )
        mode, name = candidates[0]
    name = name or "meshcentral"
    paths = []
    packages = []
    if mode == "systemd":
        pid = int(service(name))
        if not pid:
            raise ValueError("Le service indiqué est arrêté.")
        proc = Path("/proc") / str(pid)
        cwd = (proc / "cwd").resolve(strict=True)
        args = (proc / "cmdline").read_bytes().decode().strip("\0").split("\0")
        for i, a in enumerate(args):
            if a.endswith("meshcentral.js"):
                packages.append((cwd / a).resolve().parent / "package.json")
            for opt in ["--configfile", "--datapath"]:
                if a.lower() == opt or a.lower().startswith(opt + "="):
                    val = a.split("=", 1)[1] if "=" in a else args[i + 1]
                    paths.append(
                        cwd / val / ("config.json" if opt == "--datapath" else "")
                    )
        paths.extend([cwd / "meshcentral-data/config.json", cwd / "config.json"])
        packages.extend(
            [cwd / "node_modules/meshcentral/package.json", cwd / "package.json"]
        )
        read = lambda p: p.read_text(encoding="utf-8")
    elif mode == "docker":
        mounts = json.loads(
            output("docker", "inspect", "--format", "{{json .Mounts}}", name)
        )
        for m in mounts:
            if m["RW"] and m["Type"] in ("bind", "volume"):
                if Path(m["Destination"]).name == "config.json":
                    raise ValueError(
                        "Montez le dossier de données entier pour le remplacement atomique."
                    )
                root = Path(m["Source"])
                paths.extend(
                    [root / "config.json", root / "meshcentral-data/config.json"]
                )
        packages = [
            Path(p)
            for p in [
                "/opt/meshcentral/node_modules/meshcentral/package.json",
                "/opt/meshcentral/package.json",
                "/app/node_modules/meshcentral/package.json",
                "/usr/local/lib/node_modules/meshcentral/package.json",
            ]
        ]
        read = lambda p: output("docker", "exec", name, "cat", str(p))
    else:
        raise ValueError("Mode inconnu")
    paths = list(dict.fromkeys(p.resolve() for p in paths if p.is_file()))
    path = Path(q["path"]).resolve() if q.get("path") else next(iter(paths), None)
    if not path or not path.is_file() or (mode == "docker" and path not in paths):
        raise ValueError(
            "Indiquez le chemin de config.json sur l’hôte ou vérifiez le volume Docker."
        )
    if not q.get("path") and len(paths) > 1:
        raise ValueError(
            "Plusieurs fichiers possibles. Précisez le chemin de config.json."
        )
    for p in [Path(q["package"])] if q.get("package") else packages:
        try:
            meta = json.loads(read(p))
        except (OSError, ValueError, subprocess.SubprocessError):
            continue
        if meta.get("name", "").lower() == "meshcentral":
            return mode, name, path, str(p), meta["version"]
    raise ValueError(
        "Indiquez le chemin du package.json de MeshCentral dans l’installation."
    )


def docker_port(name, internal):
    """Résout le port publié à chaque contrôle, même s’il change après redémarrage."""
    ports = (
        json.loads(
            output(
                "docker", "inspect", "--format", "{{json .NetworkSettings.Ports}}", name
            )
        )
        or {}
    )
    for entry in ports.get(str(internal) + "/tcp") or []:
        if entry["HostIp"] in ("0.0.0.0", "127.0.0.1", ""):
            return int(entry["HostPort"])
    return internal
