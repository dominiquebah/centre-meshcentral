"""Transaction de configuration exécutée sur l’hôte Linux par SSH.

Le client joint discovery.py avant ce module dans le même programme.
L’entrée standard transporte une requête JSON et la sortie standard est
réservée à la réponse JSON. Les messages des outils système ne doivent
donc jamais être écrits sur la sortie standard.

Le verrou sur le répertoire survit au remplacement atomique de config.json.
Il coordonne les instances du Centre. Les éditeurs externes ne respectent
pas forcément ce verrou, d’où les contrôles complémentaires sur les octets.
Les sauvegardes complètes restent sur le serveur. Seuls les champs gérés
sont extraits pour les formulaires et pour les aperçus de restauration.
"""

import os, json, sys, re, hashlib, fcntl, subprocess, time, tempfile, signal
from pathlib import Path

# Sous SSH, ces fonctions précèdent déjà ce module dans le flux envoyé.
# Un import local (tests ou maintenance) utilise le fichier voisin.
if "find_target" not in globals():
    from discovery import output, docker_port, find_target

MODE, NAME, VERSION, DOMAIN = "systemd", "meshcentral", None, ""
CAT = {"1.3.2": {"exclude": []}}
DETAIL = {}
P = Path("/etc/meshcentral/config.json")
B = Path("/var/backups/centre-mesh")
V = Path("/opt/meshcentral/node_modules/meshcentral/package.json")


def unique_object(pairs):
    """Refuse les doublons JSON qui seraient perdus lors d’une réécriture."""
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError(
            "Le fichier contient des clés JSON en double. Aucune écriture effectuée."
        )
    return result


def key(o, k):
    """Retrouve une clé sans changer sa casse d’origine."""
    if not isinstance(o, dict):
        raise ValueError(
            "Format de rubrique incompatible. Vérifiez le fichier de configuration."
        )
    matches = [x for x in o if x.lower() == k.lower()]
    if len(matches) > 1:
        raise ValueError(
            "Deux paramètres ne diffèrent que par la casse. Corrigez le fichier avant de continuer."
        )
    return matches[0] if matches else k


def _strict_equal(a, b):
    """Égalité stricte type + valeur : un booléen ne vaut jamais un nombre."""
    return type(a) is type(b) and a == b


# Résout un chemin dans les paramètres serveur ou dans le domaine principal.
def field(c, k, create=False):
    """Résout le parent et le nom du champ, avec création optionnelle.

    Un parent non-objet (section booléenne) rend ses enfants indisponibles à la
    lecture et refuse toute écriture : on ne convertit jamais silencieusement un
    booléen en objet. Les clés en double (même casse) sont refusées par ``key``.
    """
    a, *parts = k.split(".")
    o = c["settings"] if a == "s" else c["domains"][DOMAIN]
    for p in parts[:-1]:
        if not isinstance(o, dict):
            if create:
                raise ValueError("Impossible d'écrire un enfant d'une section non-objet.")
            return {}, k
        name = key(o, p)
        if create and name not in o:
            o[name] = {}
        o = o.get(name, {})
    if not isinstance(o, dict):
        if create:
            raise ValueError("Impossible d'écrire un enfant d'une section non-objet.")
        return {}, k
    return o, key(o, parts[-1])


def descendable(c, k):
    """Vrai si le chemin ne descend que dans des objets (champ éditable)."""
    a, *parts = k.split(".")
    o = c["settings"] if a == "s" else c["domains"][DOMAIN]
    for p in parts[:-1]:
        if not isinstance(o, dict):
            return False
        o = o.get(key(o, p), {})
    return isinstance(o, dict)


# Filtre les valeurs pour éviter de rapatrier le fichier complet.
def select(c, keys):
    """Extrait seulement les champs demandés pour le profil.

    Une section booléenne (ex. « sqlite3 » à faux) rend ses enfants
    indisponibles sans interrompre la lecture des autres rubriques.
    """
    out = {}
    for k in keys:
        o, n = field(c, k)
        if n in o:
            out[k] = o[n]
    return out


# Remplace atomiquement le fichier en conservant propriétaire, groupe et permissions.
def write(data):
    """Remplace le fichier atomiquement en préservant propriétaire et permissions."""
    st = P.stat()
    # Le fichier temporaire reste sur le même volume pour garantir le renommage.
    # En cas d’échec de permissions, aucune copie orpheline ne doit rester.
    tmp = tempfile.NamedTemporaryFile(dir=P.parent, delete=False)
    try:
        with tmp:
            tmp.write(data)
            tmp.flush()
            os.fchown(tmp.fileno(), st.st_uid, st.st_gid)
            os.fchmod(tmp.fileno(), st.st_mode & 0o777)
            os.fsync(tmp.fileno())
        os.replace(tmp.name, P)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def snapshots():
    """Ne propose que les sauvegardes de cette installation (préfixe du chemin).

    Les anciennes copies au nom daté, sans provenance, sont exposées à part
    par legacy_snapshots() pour ne pas être confondues avec les nôtres quand
    plusieurs installations partagent le même dossier de sauvegarde.
    """
    source = hashlib.sha256(str(P).encode()).hexdigest()[:8]
    return sorted(
        (
            p
            for p in B.glob("*.json")
            if not p.is_symlink() and p.is_file()
            and p.name.startswith(source + "-")
        ),
        reverse=True,
    )[:20]


def legacy_snapshots():
    """Copies anciennes au nom daté, sans provenance connue."""
    return sorted(
        (
            p
            for p in B.glob("*.json")
            if not p.is_symlink() and p.is_file()
            and re.fullmatch(r"[0-9]{8}-[0-9]{6}\.json", p.name)
        ),
        reverse=True,
    )[:20]


def backup(raw):
    """Réserve un nom exclusif et une copie privée, même si deux opérations se suivent."""
    B.mkdir(mode=0o700, parents=True, exist_ok=True)
    if B.is_symlink() or B.stat().st_mode & 0o022:
        raise ValueError(
            "Le dossier de sauvegarde doit être privé et sans lien symbolique."
        )
    # Le fichier temporaire privé reste invisible dans l’historique.
    # Un lien physique publie la copie complète sans écraser un nom existant.
    with tempfile.NamedTemporaryFile(dir=B) as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
        source = hashlib.sha256(str(P).encode()).hexdigest()[:8]
        for attempt in range(3):
            path = B / (source + "-" + time.strftime("%Y%m%d-%H%M%S") + ".json")
            try:
                os.link(stream.name, path)
            except FileExistsError:
                time.sleep(0.55)
                continue
            # Rendre le nom durable avant de modifier la configuration.
            dossier = os.open(B, os.O_RDONLY)
            try:
                os.fsync(dossier)
            finally:
                os.close(dossier)
            return
    raise ValueError("Sauvegarde déjà en cours. Actualisez puis réessayez.")


# Port configuré à contrôler après un changement de s.port (systemd).
CHECK_PORT = None


# Contrôle le service et la réponse HTTP locale derrière le proxy.
def healthy():
    """Contrôle la cible et sa réponse HTTP locale."""
    if MODE == "docker":
        if (
            output("docker", "inspect", "--format", "{{.State.Running}}", NAME)
            != "true"
        ):
            return False
    elif subprocess.run(["systemctl", "is-active", "--quiet", NAME]).returncode:
        return False
    port = docker_port(NAME, CHECK_PORT or PORT) if MODE == "docker" else (CHECK_PORT or PORT)
    return (
        subprocess.run(
            [
                "curl",
                "--noproxy",
                "*",
                "-fsS",
                "--max-time",
                "3",
                "--resolve",
                f"{HOST}:{port}:127.0.0.1",
                "-H",
                "Host: " + HOST,
                f"{PROTO}://{HOST}:{port}/",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        ).returncode
        == 0
    )


def restart():
    """Redémarre la cible et attend la disponibilité du service."""
    subprocess.run(
        ["docker" if MODE == "docker" else "systemctl", "restart", NAME],
        check=True,
        stdout=subprocess.DEVNULL,
        timeout=100,
    )
    deadline = time.monotonic() + 65
    while time.monotonic() < deadline:
        time.sleep(1)
        try:
            if healthy():
                return True
        except subprocess.SubprocessError:
            continue
    return False


# Sérialise les demandes du centre et libère systématiquement le verrou.
def main(q):
    """Verrouille le dossier pendant la transaction."""
    lock = os.open(P.parent, os.O_RDONLY)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return process(q)
    finally:
        os.close(lock)


# Refuse les modifications concurrentes, sauvegarde puis rétablit le fichier en cas d’échec.
def process(q):
    """Vérifie la version et l’empreinte, sauvegarde puis restaure en cas d’échec."""
    global CHECK_PORT
    raw = P.read_bytes()
    c = json.loads(raw, object_pairs_hook=unique_object)
    if (
        not isinstance(c, dict)
        or not isinstance(c.get("settings"), dict)
        or not isinstance(c.get("domains"), dict)
    ):
        return dict(error="Le fichier doit contenir les objets settings et domains.")
    h = hashlib.sha256(raw).hexdigest()
    version = VERSION or json.loads(V.read_text(encoding="utf-8"))["version"]
    if not isinstance(c["domains"].get(DOMAIN), dict):
        return dict(error="Domaine absent de la configuration.")
    keys = [k for k in q["keys"] if k not in CAT.get(version, {}).get("exclude", [])]
    if DETAIL:
        h = hashlib.sha256(
            (h + json.dumps(DETAIL, sort_keys=True) + version).encode()
        ).hexdigest()
    changes = q.get("changes", {})
    if changes:
        if version not in CAT or q["hash"] != h:
            return dict(
                error="Configuration ou version modifiée. Actualisez avant de continuer."
            )
        if not healthy():
            return dict(error="Service indisponible. Écriture annulée.")
        for k, v in changes.items():
            if k not in keys or k.endswith((".companyName", ".serviceName")):
                raise ValueError
            o, n = field(c, k, v is not None)
            if v is None:
                o.pop(n, None)
                if not o and k.count(".") == 2:
                    parent, section = field(c, k.rsplit(".", 1)[0])
                    if parent.get(section) == {}:
                        parent.pop(section)
            else:
                o[n] = v
        CHECK_PORT = c.get("settings", {}).get("port")
        signal.signal(signal.SIGHUP, signal.SIG_IGN)
        backup(raw)
        if P.read_bytes() != raw:
            return dict(error="Modification simultanée. Actualisez.")
        candidate = (json.dumps(c, ensure_ascii=False, indent=2) + "\n").encode()
        write(candidate)
        try:
            if not restart():
                raise RuntimeError
        except Exception:
            if P.read_bytes() != candidate:
                return dict(
                    error="Le fichier a changé pendant le redémarrage. Vérifiez le service et la sauvegarde avant toute nouvelle écriture."
                )
            CHECK_PORT = json.loads(raw).get("settings", {}).get("port")
            write(raw)
            try:
                if restart():
                    return dict(
                        error="Échec du démarrage. Configuration précédente restaurée et service vérifié."
                    )
            except Exception:
                pass
            return dict(error="Fichier restauré. Service à vérifier immédiatement.")
        result = process(dict(keys=q["keys"]))
        if not result.get("ok"):
            return dict(
                error=(
                    "Service indisponible après relecture. La configuration écrite "
                    "est en place et une sauvegarde est disponible dans l'historique. "
                    "Vérifiez le service."
                )
            )
        if any(
            not _strict_equal(result["values"].get(k), v)
            for k, v in changes.items()
        ):
            return dict(
                error="Les réglages relus diffèrent des valeurs demandées. Vérifiez la configuration avant de continuer."
            )
        old_port = json.loads(raw).get("settings", {}).get("port")
        new_port = result.get("values", {}).get("s.port")
        if new_port is not None and new_port != old_port:
            result = dict(result, new_port=new_port)
        return result
    backups = snapshots()
    legacy = legacy_snapshots()
    old = next((x for x in backups + legacy if x.name == q.get("preview")), None)
    preview = None
    ignored = []
    if q.get("preview"):
        if old is None:
            return dict(error="Sauvegarde indisponible. Actualisez la liste.")
        try:
            saved = json.loads(old.read_bytes(), object_pairs_hook=unique_object)
            if DOMAIN not in saved.get("domains", {}):
                raise KeyError
            # Une sauvegarde peut contenir des champs désormais indisponibles
            # (ex. enfant d'une section booléenne ou exclu par la version).
            # Ils sont ignorés et signalés à l'utilisateur.
            editable = set(k for k in keys if descendable(c, k))
            read = select(saved, q["keys"])
            ignored = [k for k in read if k not in editable]
            preview = {k: read[k] for k in read if k in editable}
        except (ValueError, TypeError, KeyError, AttributeError):
            return dict(error="Sauvegarde incompatible avec le domaine sélectionné.")
    return dict(
        hash=h,
        values=select(c, keys),
        available=[k for k in keys if descendable(c, k)],
        known=version in CAT,
        detail=DETAIL,
        version=version,
        ok=healthy(),
        history=[x.name for x in backups],
        legacy=[x.name for x in legacy],
        preview=preview,
        ignored=ignored,
    )


if __name__ == "__main__":
    query = json.load(sys.stdin)
    try:
        HOST, PORT, PROTO = (
            query["host"],
            int(query["port"]),
            query.get("protocol", "http"),
        )
        CAT = query["catalogue"]
        DOMAIN = query.get("domain", "")
        MODE, NAME, P, package, VERSION = find_target(query)
        DETAIL = dict(
            mode=MODE, target=NAME, path=str(P), package=package, domain=DOMAIN
        )
        B = (
            Path(query["backup"])
            if query.get("backup")
            else B / hashlib.sha256(str(P).encode()).hexdigest()[:16]
        )
        result = main(query)
    except PermissionError:
        result = dict(error="Droits insuffisants sur le serveur.")
    except (json.JSONDecodeError, UnicodeError):
        result = dict(error="Configuration JSON illisible ou non standard.")
    except ValueError as exc:
        result = dict(error=str(exc))
    except Exception:
        result = dict(
            error="Vérifiez le service, ses permissions, Python 3, curl et les chemins sur le serveur."
        )
    print(json.dumps(result))
