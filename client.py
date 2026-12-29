"""Contrat commun de transport entre les deux interfaces et l’hôte Linux.

Le programme garde les profils dans le dossier utilisateur. Il n’accepte
aucun mot de passe dans ces fichiers. SSH gère l’authentification.
Une lecture retourne les valeurs disponibles, la version, la cible résolue
et une empreinte. Les modifications doivent reprendre cette empreinte.
Les profils et les commandes sont validés séparément avant le transport.
Le mode de démonstration répond en mémoire, sans ouvrir de connexion SSH.
"""

from languages import tr
from pathlib import Path
from fields import fields, choices
import updates
import unicodedata
import json, os, subprocess, re, shlex, tempfile, shutil

base = Path(__file__).resolve().parent
directory = Path.home() / ".config/centre-mesh"
catalogue = json.loads((base / "versions.json").read_text(encoding="utf-8"))


def profiles():
    """Associe les noms de profils aux fichiers personnels."""
    result = {}
    if (directory / "server.json").exists():
        result["Principal"] = directory / "server.json"
    for path in sorted((directory / "profiles").glob("*.json")):
        result[path.stem] = path
    return result


# Le profil décrit une destination. Les commandes et les valeurs ne peuvent
# provenir que de l’action explicite du client, jamais du fichier de profil.
PROFILE_KEYS = frozenset(
    "ssh host public port protocol mode target domain path package backup".split()
)


def validate(c):
    """Vérifie alias, adresse, chemins absolus et ports."""
    if not isinstance(c, dict) or set(c) - PROFILE_KEYS:
        raise ValueError(
            tr(
                "Profil invalide ou champs inconnus. Comparez au fichier server.example.json."
            )
        )
    c = c.copy()
    for k, v in c.items():
        if k not in ("port", "public") and (
            not isinstance(v, str) or not v.isprintable()
        ):
            raise ValueError((tr("Champ invalide · ") + str(k)))
    if not re.fullmatch(r"[a-zA-Z0-9][.a-zA-Z0-9_-]*", c.get("ssh", "")):
        raise ValueError(tr("Indiquez un alias OpenSSH valide."))
    host = c.get("host", "")
    if len(host) > 253 or not all(
        re.fullmatch(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?", label)
        for label in host.split(".")
    ):
        raise ValueError(tr("Indiquez le nom DNS sans https:// ni chemin."))
    if c.get("protocol", "http") not in ("http", "https") or c.get(
        "mode", "auto"
    ) not in ("auto", "systemd", "docker"):
        raise ValueError(tr("Mode ou protocole de contrôle invalide."))
    for key in ["port", "public"]:
        v = str(c.get(key, 443))
        if not re.fullmatch("[0-9]{1,5}", v) or not 1 <= int(v) <= 65535:
            raise ValueError(tr("Indiquez des ports compris entre 1 et 65535."))
        c[key] = int(v)
    for key in ["path", "package", "backup"]:
        if c.get(key) and (not c[key].startswith("/") or ".." in c[key].split("/")):
            raise ValueError(
                tr("Utilisez un chemin absolu Linux sans remontée de dossier.")
            )
    return c


def save(name, c):
    """Sauvegarde le profil précédent et remplace le fichier atomiquement."""
    c = validate(c)
    if not re.fullmatch(r"[\w][\w .-]{0,47}", name):
        raise ValueError(tr("Nom de profil invalide."))
    target = profiles().get(name, directory / "profiles" / (name + ".json"))
    target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if target.exists():
        shutil.copy2(target, target.with_suffix(".bak"))
    with tempfile.NamedTemporaryFile("w", dir=target.parent, delete=False) as t:
        json.dump(c, t, ensure_ascii=True, indent=2)
    os.replace(t.name, target)
    return target


def load(name):
    """Charge un profil et adapte le format historique."""
    c = json.loads(profiles()[name].read_text(encoding="utf-8"))
    if not isinstance(c, dict):
        raise ValueError(tr("Le profil doit être un objet JSON."))
    if name == "Principal" and "mode" not in c:
        c.update(
            mode="systemd", target="meshcentral", backup="/var/backups/centre-mesh"
        )
    return validate(c)


def address(c):
    """Construit l’adresse publique HTTPS du profil."""
    return (
        "https://"
        + c["host"]
        + (":" + str(c["public"]) if c.get("public", 443) != 443 else "")
        + "/"
    )


def request(config=None, **args):
    """Envoie les clés actives par SSH ou sert la démo hors ligne."""
    demo = config is None
    if demo:
        if args:
            return {"error": tr("Démonstration locale. Aucun changement envoyé.")}
        return dict(
            ok=True,
            version="1.3.3",
            history=[],
            preview=None,
            hash="",
            values={
                "s.agentPong": 60,
                "d.userConsentFlags.desktopprompt": True,
                "d.userConsentFlags.desktopnotify": True,
                "d.userConsentFlags.desktopprivacybar": True,
            },
        )

    if args.get("changes"):
        try:
            check({}, args["changes"], partial=True)
        except (ValueError, KeyError, TypeError):
            return {
                "error": tr("Modification invalide. Vérifiez les champs avant envoi.")
            }
    config = validate(config.copy())
    source = "\n".join(
        (base / name).read_text(encoding="utf-8")
        for name in ("discovery.py", "remote.py")
    )
    cmd = "python3 -c " + shlex.quote(source)
    # Les chemins et les valeurs ne sont jamais interpolés dans la commande SSH.
    payload = {**config, **args, "keys": list(fields), "catalogue": updates.catalog()}
    try:
        return transport(config["ssh"], cmd, payload)
    except FileNotFoundError:
        return {
            "error": tr(
                "Client OpenSSH introuvable. Installez la commande ssh sur ce poste."
            )
        }
    except subprocess.TimeoutExpired:
        return {
            "error": tr(
                "Délai dépassé. Actualisez le serveur et vérifiez ses réglages avant toute nouvelle écriture."
            )
        }
    except (ValueError, UnicodeError):
        return {
            "error": tr(
                "Réponse SSH illisible. Vérifiez Python 3 et les messages de connexion du serveur."
            )
        }


def transport(alias, cmd, payload):
    """Sépare la commande fixe du message JSON et ne journalise pas la réponse brute."""
    p = subprocess.run(
        [
            "ssh",
            "-T",
            "-oBatchMode=yes",
            "-oStrictHostKeyChecking=yes",
            "-oConnectTimeout=8",
            alias,
            cmd,
        ],
        input=json.dumps(payload).encode(),
        capture_output=True,
        timeout=390 if payload.get("changes") else 65,
    )
    if p.returncode:
        return {
            "error": tr(
                "Connexion impossible. Vérifiez l’alias SSH, la clé d’hôte, les droits et Python sur le serveur."
            )
        }
    response = json.loads(p.stdout)
    # Vérifier le contrat commun aux deux interfaces avant tout affichage.
    if not isinstance(response, dict):
        raise ValueError(tr("Réponse incomplète"))
    if "error" in response:
        message = response["error"]
        if not isinstance(message, str) or not message.strip():
            raise ValueError(tr("Réponse incomplète"))
        return {"error": tr(message)}

    attendus = {
        "values": dict, "version": str, "available": list, "hash": str,
        "ok": bool, "known": bool, "history": list, "detail": dict,
        "preview": (dict, type(None)), "ignored": list,
    }
    if any(k not in response or not isinstance(response[k], nature)
           for k, nature in attendus.items()):
        raise ValueError(tr("Réponse incomplète"))
    if (not response["version"].strip() or not response["hash"].strip()
            or any(not isinstance(item, str) for k in ("history", "available")
                   for item in response[k])
            or not set(response["available"]).issubset(payload["keys"])
            or (payload.get("preview") and response["preview"] is None)):
        raise ValueError(tr("Réponse incomplète"))
    return response


def target_summary(config, data, changes):
    """Affiche la cible réellement détectée et la portée des modifications."""
    info = data.get("detail", {})
    server = sum(k.startswith("s.") for k in changes)
    domain = info.get("domain") or tr("principal")
    return (
        str(address(config))
        + " · MeshCentral "
        + str(data["version"])
        + "\n"
        + str(info.get("mode", ""))
        + " · "
        + str(info.get("target", ""))
        + " · "
        + str(info.get("path", ""))
        + tr("\nTous les domaines : ")
        + str(server)
        + tr(" · Domaine ")
        + str(domain)
        + " : "
        + str(len(changes) - server)
        + "\n"
    )


def check(values, pending, partial=False):
    """Contrôle les types, les bornes, les choix et les dépendances avant envoi."""
    merged = {**values, **pending}
    for k, v in pending.items():
        g, label, m = fields[k]
        if k.endswith((".companyName", ".serviceName")):
            raise ValueError(label)
        if v is None:
            continue
        if m["type"] == "string":
            if m.get("union"):
                kinds = m.get("union_kinds") or []
                if v is None:
                    pass
                elif isinstance(v, str) and "string" in kinds:
                    pass
                elif isinstance(v, list) and "array" in kinds:
                    if any(not isinstance(x, str) for x in v):
                        raise ValueError(label)
                elif isinstance(v, bool) and "boolean" in kinds:
                    pass
                else:
                    raise ValueError(label)
            elif not isinstance(v, str) or "\x00" in v:
                raise ValueError(label)
        opts = choices.get(k.split(".")[-1])
        if m["type"] == "boolean" and type(v) != bool:
            raise ValueError(label)
        if opts and v not in opts:
            raise ValueError(label)
        if m["type"] == "integer" and (
            type(v) != int
            or not m.get("minimum", 0)
            <= v
            <= m.get("maximum", 2147483647)
        ):
            raise ValueError(label)
        if m["type"] == "number" and (
            isinstance(v, bool)
            or not isinstance(v, (int, float))
            or not m.get("minimum", 0)
            <= v
            <= m.get("maximum", 2147483647)
        ):
            raise ValueError(label)
        if k.endswith("Color") and not re.fullmatch("#[0-9a-fA-F]{6}", v):
            raise ValueError(tr("Utilisez le format #009988."))
        if k.endswith(".image") and not re.fullmatch(r"[\w .-]+\.png", v, re.I):
            raise ValueError(tr("Indiquez un fichier PNG sans chemin."))
    if (
        any(k in pending for k in ("s.browserPing", "s.browserPong"))
        and merged.get("s.browserPing")
        and merged.get("s.browserPong")
    ):
        raise ValueError(tr("Choisissez Ping ou Pong pour le navigateur."))
    if merged.get("s.agentPing") and merged.get("s.agentPong"):
        raise ValueError(tr("Choisissez Ping ou Pong."))
    if not partial and any("Enrollment" in k for k in pending):
        a = [
            merged.get("s.agentEnrollmentRateLimitByIP." + x)
            for x in ["minutes", "agents", "autoBlock"]
        ]
        if any(x is not None for x in a) and not all(a[:2]):
            raise ValueError(tr("Renseignez le nombre et la durée ensemble."))


def matches(query, *parts):
    """Trouve les mots saisis dans n’importe quel ordre, même sans les accents."""

    def fold(text):
        """Normalise les caractères sans modifier les noms envoyés au serveur."""
        return "".join(
            ch
            for ch in unicodedata.normalize("NFD", text.casefold())
            if not unicodedata.combining(ch)
        )

    text = fold(" ".join(parts))
    return all(word in text for word in fold(query).split())


def same(v, old):
    """Compare une saisie typée à une valeur lue, par type JSON.

    Un booléen n'est jamais confondu avec une chaîne ni avec un nombre :
    False != "false" et True != 1. Seuls les nombres entiers et décimaux
    se comparent entre eux (1 == 1.0).
    """
    if old == "" and v is None:
        return True
    if v is None or old is None:
        return v is None and old is None
    if isinstance(v, bool) or isinstance(old, bool):
        return type(v) is bool and type(old) is bool and v == old
    if isinstance(v, (int, float)) and isinstance(old, (int, float)):
        return v == old
    return type(v) is type(old) and v == old


def kind_of(v):
    """Type JSON d'une valeur, pour le choix d'une union."""
    if isinstance(v, bool):
        return "boolean"
    if isinstance(v, (list, dict)):
        return "array"
    if isinstance(v, (int, float)):
        return "number"
    return "string"


def type_label(kind):
    """Libellé lisible d'un type d'union."""
    return tr(
        {
            "boolean": "Booléen",
            "string": "Texte",
            "array": "Tableau",
            "number": "Nombre",
            "integer": "Entier",
        }.get(kind, kind)
    )


def coerce_union(text, kind):
    """Convertit une saisie texte selon le type d'union choisi.

    Une saisie non conforme au type reste une chaîne : client.check la refuse
    ensuite au lieu de deviner un type.
    """
    if text is None:
        return None
    if kind == "boolean":
        low = str(text).strip().lower()
        if low in ("true", "1", "yes", "on"):
            return True
        if low in ("false", "0", "no", "off"):
            return False
        return text
    if kind == "array":
        try:
            return json.loads(text)
        except (ValueError, TypeError):
            return text
    return text
