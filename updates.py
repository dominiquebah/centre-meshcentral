"""Veille GitHub et gestion des catalogues de compatibilité locaux.

Le numéro de version de cette application et celui de MeshCentral sont
indépendants. Les données téléchargées sont analysées comme du JSON.
Une rubrique inconnue ne devient pas automatiquement modifiable. L’utilisateur
examine le bilan et active les options compatibles. L’empreinte des copies
locales permet de détecter une altération du cache après téléchargement.
Le retour arrière de catalogue ne touche jamais les profils ni le serveur.
"""

from languages import tr
import hashlib
import json
import os
import re
import tempfile
import time
import urllib.request
from pathlib import Path
from fields import fields

BASE = Path(__file__).resolve().parent
HOME = Path.home() / ".config/centre-mesh/updates"
UPSTREAM = "MeshCentral-org/MeshCentral"
RELEASE = json.loads((BASE / "release.json").read_text(encoding="utf-8"))
INCLUDED = json.loads((BASE / "versions.json").read_text(encoding="utf-8"))


def version(tag):
    """Convertit une version stable en triplet comparable."""
    if not isinstance(tag, str) or not re.fullmatch(
        r"v?[0-9]{1,6}\.[0-9]{1,6}\.[0-9]{1,6}", tag
    ):
        raise ValueError(tr("Version stable attendue au format 1.2.3."))
    return tuple(map(int, tag.lstrip("v").split(".")))


REFERENCE = max(INCLUDED, key=version)


def read(name, default):
    """Charge le cache utilisateur avec repli sur la valeur fournie."""
    try:
        data = json.loads((HOME / name).read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else default
    except (OSError, ValueError):
        return default


def store(name, obj):
    """Le renommage évite de laisser un index tronqué après une interruption."""
    HOME.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        dir=HOME, mode="w", encoding="utf-8", delete=False
    ) as t:
        json.dump(obj, t, ensure_ascii=False, indent=2)
        t.flush()
        os.fsync(t.fileno())
    os.replace(t.name, HOME / name)


def repository(text):
    """Normalise une adresse publique GitHub en propriétaire et dépôt."""
    text = (
        re.sub(r"^https://github\.com/", "", text.strip())
        .rstrip("/")
        .removesuffix(".git")
    )
    if text and not re.fullmatch(
        r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_][A-Za-z0-9_.-]{0,99}", text
    ):
        raise ValueError(tr("Indiquez propriétaire/dépôt ou son URL GitHub publique."))
    return text


def preferences():
    """Fusionne les choix utilisateur et les valeurs intégrées."""
    return {"auto": True, "repo": RELEASE["repository"], **read("preferences.json", {})}


def download(url):
    """Télécharge une réponse HTTPS de taille limitée."""
    req = urllib.request.Request(
        url, headers={"User-Agent": "Centre-MeshCentral/" + RELEASE["version"]}
    )
    with urllib.request.urlopen(req, timeout=12) as res:
        if not res.geturl().startswith(
            ("https://api.github.com/", "https://raw.githubusercontent.com/")
        ):
            raise ValueError(tr("Adresse de téléchargement inattendue."))
        data = res.read(2000001)
    if len(data) > 2000000:
        raise ValueError(tr("Réponse trop volumineuse."))
    return data


def latest(repo):
    """Retourne le tag de la dernière publication stable (ignore les versions non logicielles)."""
    releases = json.loads(
        download(
            "https://api.github.com/repos/" + repository(repo) + "/releases?per_page=100"
        )
    )
    best = None
    for release in releases:
        if release.get("prerelease") or release.get("draft"):
            continue
        try:
            v = version(release["tag_name"])
        except ValueError:
            continue
        if best is None or v > best[0]:
            best = (v, release["tag_name"])
    if best is None:
        raise ValueError(tr("Aucune version stable trouvée."))
    return best[1]


def flatten(doc):
    """Compare les clés du serveur et des domaines, y compris les groupes imbriqués."""
    props = doc["properties"]
    out = {}

    def walk(prefix, node):
        """Indexe récursivement les propriétés nommées."""
        for k, m in node.get("properties", {}).items():
            if not isinstance(m, dict):
                raise ValueError(tr("Propriété non reconnue."))
            key = prefix + "." + k
            out[key] = {
                a: b
                for a, b in m.items()
                if a in ("type", "minimum", "maximum", "default", "enum")
            }
            walk(key, m)

    walk("s", props["settings"])
    walk("d", props["domains"]["additionalProperties"])
    if len(out) < 100:
        raise ValueError(tr("Schéma incomplet."))
    return out


def analyse(data):
    """Compare le nouveau schéma à la référence et exclut les incompatibilités."""
    old = flatten(json.loads((BASE / "schema.json").read_bytes()))
    new = flatten(json.loads(data))
    changed = {k for k in old.keys() & new.keys() if old[k] != new[k]}
    # Une modification du groupe parent peut aussi changer la portée de ses enfants.
    excluded = [
        k
        for k in fields
        if k not in new or any(k == x or k.startswith(x + ".") for x in changed)
    ]
    if not set(fields) - set(excluded):
        raise ValueError(tr("Aucun paramètre compatible."))
    return dict(
        added=sorted(new.keys() - old.keys()),
        removed=sorted(old.keys() - new.keys()),
        changed=sorted(changed),
        exclude=excluded,
    )


def source(tag):
    """Construit l’URL officielle du schéma pour un tag validé."""
    version(tag)
    return f"https://raw.githubusercontent.com/{UPSTREAM}/{tag}/meshcentral-config-schema.json"


def inspect_schema(tag):
    """Vérifie l’empreinte et prépare le bilan de compatibilité."""
    data = download(source(tag))
    digest = hashlib.sha256(data).hexdigest()
    v = tag.lstrip("v")
    if v in INCLUDED and digest != INCLUDED[v]["sha256"]:
        raise ValueError(
            tr(
                "Le schéma publié diffère de la copie intégrée. Vérification manuelle requise."
            )
        )
    return dict(tag=tag, digest=digest, data=data, **analyse(data))


def entries():
    """Relit la sélection locale des catalogues."""
    return read("active.json", {})


def catalog():
    """Revalide les copies locales contre les champs de la version installée."""
    result = INCLUDED.copy()
    for v, item in entries().items():
        try:
            if v in INCLUDED or version(v) <= version(REFERENCE):
                continue
            digest = item["digest"]
            if not re.fullmatch("[a-f0-9]{64}", digest):
                continue
            data = (HOME / (digest + ".json")).read_bytes()
            if hashlib.sha256(data).hexdigest() != digest:
                continue
            result[v] = dict(
                source=source(item["tag"]),
                sha256=digest,
                exclude=analyse(data)["exclude"],
            )
        except (ValueError, TypeError, KeyError, OSError, AttributeError):
            continue
    return result


def activate(report):
    """Active uniquement les champs du catalogue français restés identiques."""
    tag = report["tag"]
    v = tag.lstrip("v")
    data = report["data"]
    if version(tag) <= version(REFERENCE):
        raise ValueError(tr("Version déjà couverte ou antérieure."))
    digest = hashlib.sha256(data).hexdigest()
    if digest != report["digest"] or analyse(data)["exclude"] != report["exclude"]:
        raise ValueError(tr("Analyse périmée."))
    previous = entries()
    if v in previous and previous[v]["digest"] == digest and v in catalog():
        return
    HOME.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=HOME, delete=False) as tmp:
        tmp.write(data)
    os.replace(tmp.name, HOME / (digest + ".json"))
    store("previous.json", previous)
    store("active.json", {**previous, v: dict(tag=tag, digest=digest)})


def restore():
    """Échange la sélection courante et la précédente."""
    old = read("previous.json", None)
    if old is None:
        raise ValueError(tr("Aucune sauvegarde de catalogue."))
    current = entries()
    store("active.json", old)
    store("previous.json", current)


def check(force=False):
    """Contrôle léger au démarrage, au plus une fois par jour après un succès."""
    prefs = preferences()
    if not force and not prefs["auto"]:
        return {}
    cache = read("latest.json", {})
    cache_time = cache.get("time")
    if not isinstance(cache_time, (int, float)):
        cache_time = 0
    has_error = any(str(k).endswith("_error") for k in cache)
    delay = 3600 if has_error else 86400
    if (
        not force
        and cache.get("repo") == prefs["repo"]
        and 0 <= time.time() - cache_time < delay
    ):
        return cache
    result = dict(repo=prefs["repo"], time=time.time())
    for key, repo in [("mesh", UPSTREAM), ("app", prefs["repo"])]:
        if repo:
            try:
                result[key] = latest(repo)
            except Exception:
                result[key + "_error"] = True
    store("latest.json", result)
    return result


def notice():
    """Signale une nouvelle version sans bloquer le démarrage hors ligne."""
    try:
        info = check()
        return (
            info.get("mesh")
            and version(info["mesh"]) > version(max(catalog(), key=version))
        ) or (info.get("app") and version(info["app"]) > version(RELEASE["version"]))
    except Exception:
        return False
