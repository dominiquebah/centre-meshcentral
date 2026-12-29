"""Catalogue français correspondant au schéma MeshCentral 1.3.3.

Chaque entrée associe une clé technique à un triplet composé du titre de
rubrique, du libellé et des métadonnées du schéma officiel. Le préfixe s
désigne une option de serveur et d une option du domaine sélectionné.
Le catalogue de base est copié avant le chargement des extensions pour
pouvoir comparer les versions sans dépendre des extensions personnelles.
"""

import json
import re
from collections import Counter
from languages import tr
from pathlib import Path

s = json.loads(Path(__file__).with_name("schema.json").read_text(encoding="utf-8"))[
    "properties"
]
roots = {"s": s["settings"], "d": s["domains"]["additionalProperties"]}
fields = {}


# Associe les libellés français aux types et valeurs par défaut du schéma officiel.
def add(group, path, labels):
    """Associe chaque libellé au type et aux contraintes du schéma."""
    for line in labels.splitlines():
        k, label = line.split(" ", 1)
        name = path + "." + k
        meta = roots[name[0]]
        for x in name.split(".")[1:]:
            meta = meta["properties"][x]
        fields[name] = (tr(group), tr(label), meta)


add(
    "Présence et accord",
    "d.userConsentFlags",
    """desktopprompt Demander l’accord pour le bureau
terminalprompt Demander l’accord pour le terminal
fileprompt Demander l’accord pour les fichiers
desktopnotify Signaler la connexion au bureau
terminalnotify Signaler l’ouverture du terminal
filenotify Signaler l’accès aux fichiers
desktopprivacybar Afficher le bandeau de session""",
)
add(
    "Présence et accord",
    "d",
    """desktopPrivacyBarText Texte du bandeau de session
desktopPrivacyBarMaxWidth Largeur maximale du bandeau (px)""",
)
for path, g in [
    ("consentMessages", "Demandes d’accord"),
    ("notificationMessages", "Notifications"),
]:
    add(
        g,
        "d." + path,
        """Title Titre de la fenêtre
Desktop Bureau à distance
Terminal Terminal
Files Transfert de fichiers""",
    )
add(
    "Demandes d’accord",
    "d.consentMessages",
    """consentTimeout Durée de la demande (secondes)
oldStyle Utiliser la boîte de dialogue classique""",
)
for key in roots["d"]["properties"]["consentMessages"]["properties"]:
    if key.startswith("auto"):
        scope = next(
            (
                v
                for k, v in [
                    ("Desktop", "Bureau"),
                    ("Terminal", "Terminal"),
                    ("File", "Fichiers"),
                ]
                if k in key
            ),
            "Tous les accès",
        )
        when = (
            "délai écoulé"
            if "Timeout" in key
            else "session verrouillée"
            if "Locked" in key
            else "aucun utilisateur"
        )
        add(
            "Accords automatiques",
            "d.consentMessages",
            key + " " + scope + " · " + when,
        )
add(
    "Connexion",
    "s",
    """agentPing Vérifier la réponse toutes les … secondes
agentPong Envoyer un signal toutes les … secondes
agentIdleTimeout Inactivité maximale (secondes)
wsCompression Autoriser la compression WebSocket côté serveur
agentWsCompression Compresser les échanges WebSocket
agentsInRam Garder les installateurs en mémoire
webRTC Autoriser les connexions WebRTC""",
)
add("Connexion", "d", "agentNoProxy Connexion directe sans proxy")
add(
    "Mises à jour",
    "s",
    """agentUpdateSystem Moteur de mise à jour
temporaryAgentUpdate Actualiser les agents temporaires
noAgentUpdate Suspendre les mises à jour des agents
lockAgentDownload Restreindre le téléchargement des agents
agentSignLock Lier les agents signés à ce serveur""",
)
add(
    "Sessions",
    "d.desktop",
    """viewonly Limiter le bureau à la consultation
disableconnectall Désactiver la connexion simultanée à tous""",
)
add(
    "Sessions",
    "d",
    """clipboardGet Lire le presse-papiers distant
clipboardSet Écrire dans le presse-papiers distant
agentInviteCodes Autoriser les codes d’invitation
lockAgentDownload Restreindre les téléchargements du domaine""",
)
add("Sessions", "d.files", "sftpConnect Afficher le bouton SFTP")
add("Sessions", "d.terminal", "sshConnect Afficher le bouton SSH")
add(
    "Identification",
    "d.agentTag",
    """ServerName Nom fourni par la fiche de la machine
ServerDesc Description fournie par la machine
ServerTags Étiquettes fournies par la machine""",
)
add(
    "Identification",
    "d.agentCustomization",
    """displayName Nom affiché de l’agent
description Description
companyName Organisation
serviceName Nom du service
image Illustration sur le serveur
installText Texte d’installation
foregroundColor Couleur du texte
backgroundColor Couleur de fond""",
)
add(
    "Mobile et assistant",
    "d.androidCustomization",
    """title Android · titre
subtitle Android · sous-titre
image Android · illustration""",
)
add(
    "Mobile et assistant",
    "d.assistantCustomization",
    """title Assistant · titre
image Assistant · illustration""",
)
add(
    "Inscriptions",
    "s.agentEnrollmentRateLimitByIP",
    """minutes Fenêtre de contrôle (minutes)
agents Inscriptions autorisées par adresse IP
autoBlock Bloquer l’adresse IP en cas de dépassement""",
)
choices = {
    "agentUpdateSystem": {1: "Natif", 2: "MeshCore"},
    "noAgentUpdate": {0: "Non", 1: "Oui"},
}
for i, k in enumerate(["ServerName", "ServerDesc", "ServerTags"]):
    choices[k] = dict(
        enumerate(["Ignorer", "Remplacer", "Si vide", "Ajouter"][: i + 2])
    )
add(
    "Mobile et assistant",
    "s",
    "iosDesktopHoldSeconds iOS · attente du partage d’écran, serveur (15 à 300 s)",
)
add(
    "Mobile et assistant",
    "d",
    "iosDesktopHoldSeconds iOS · attente du partage d’écran, domaine (15 à 300 s)",
)
add("Sessions", "d.terminal", "shellPolicy Terminal · comptes autorisés")
choices["shellPolicy"] = {
    "any": "Tous",
    "admin": "Service",
    "user": "Utilisateur connecté",
}

# Les deux clients partagent les mêmes fiches, bornes et listes de choix.
import modules

core_fields = fields.copy()
extension_tips = {}
packages = modules.discover(roots, {g for g, _, _ in fields.values()})
choices.update(modules.ENUMS)
for package in packages:
    if package["enabled"]:
        manifest = package["manifest"]
        extension_tips[manifest["title"]] = manifest["help"]
        for code in manifest["fields"]:
            fields[code] = (
                manifest["title"],
                modules.OPTIONS[code],
                modules.metadata(roots, code),
            )

# --- Génération automatique : toutes les options scalaires du schéma ---
# Le catalogue manuel ci-dessus couvre les réglages les plus courants avec des
# libellés français. Ce bloc ajoute toutes les autres propriétés scalaires du
# schéma officiel pour rendre la quasi-totalité des paramètres éditables.
# Les structures (tableaux, objets libres, clés dynamiques) restent hors
# formulaire : elles n'ont pas de rendu linéaire fiable. Les unions de types
# sont proposées en texte libre et les valeurs sensibles sont masquées.

_SECRET_WORDS = (
    "password", "pass", "secret", "token", "accesskey", "sessionkey", "psk",
    "credentials", "privatekey", "publickey", "encrypt", "decrypt",
    "loginkey", "agentkey", "tlscert", "agentcert", "cacert", "certificate",
)


# Sigles et noms de produits pour des rubriques et libellés lisibles.
_ACRONYMS = {
    "sql": "SQL", "db": "DB", "mysql": "MySQL", "mariadb": "MariaDB",
    "postgres": "PostgreSQL", "sqlite": "SQLite", "sqlite3": "SQLite",
    "smtp": "SMTP", "ldap": "LDAP", "oidc": "OIDC", "saml": "SAML",
    "pwa": "PWA", "amt": "AMT", "2fa": "2FA", "webrtc": "WebRTC",
    "sftp": "SFTP", "tls": "TLS", "s3": "S3", "webdav": "WebDAV",
    "yubikey": "YubiKey", "acebase": "AceBase", "crowdsec": "CrowdSec",
    "ip": "IP", "dns": "DNS", "api": "API", "ssh": "SSH",
    "http": "HTTP", "https": "HTTPS", "wss": "WSS", "url": "URL",
    "json": "JSON", "jwt": "JWT", "azure": "Azure", "google": "Google",
    "github": "GitHub", "twitter": "Twitter", "jumpcloud": "JumpCloud",
    "sendgrid": "SendGrid",
}

_GROUP_LABELS = {
    "mySQL": "MySQL", "mariaDB": "MariaDB", "postgres": "PostgreSQL",
    "sqlite3": "SQLite", "duo2factor": "Duo 2FA",
}


def _humanize(name):
    """Transforme un identifiant camelCase/snake_case en libellé lisible."""
    s = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", name)
    s = re.sub(r"[_\-]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    if not s:
        return s
    words = [_ACRONYMS.get(w.lower(), w) for w in s.split()]
    return words[0][:1].upper() + words[0][1:] + (
        " " + " ".join(words[1:]) if len(words) > 1 else ""
    )


def _scalar_leaves(node, prefix):
    """Feuilles scalaires éditables : (chemin, meta brute, type d'édition).

    Les clés contenant un point (ex. « 802.1x ») ne sont pas adressables par le
    séparateur de chemin et restent hors formulaire.
    """
    result = []
    for key, value in node.get("properties", {}).items():
        if "." in key:
            continue
        path = prefix + "." + key
        if isinstance(value.get("properties"), dict):
            result.extend(_scalar_leaves(value, path))
            continue
        kind = value.get("type")
        if isinstance(kind, list):
            # Une union n'est éditable en texte que si « string » y figure.
            # Le type « union » conserve la forme JSON (chaîne ou tableau).
            if "string" in kind:
                result.append((path, value, "union"))
        elif kind in ("boolean", "integer", "number", "string"):
            result.append((path, value, kind))
    return result


def all_scalars():
    """Liste complète des feuilles scalaires de serveur et de domaine."""
    result = []
    for prefix, node in (("s", roots["s"]), ("d", roots["d"])):
        result.extend(_scalar_leaves(node, prefix))
    return result


def _group_for(path, counts):
    """Rubrique déduite du chemin, sans concurrencer les rubriques manuelles.

    Les options d'authentification sont subdivisées par fournisseur et les
    rubriques trop petites sont regroupées, pour une barre latérale lisible.
    """
    segments = path.split(".")[1:]
    if len(segments) == 1:
        return "Serveur" if path.startswith("s.") else "Domaine"
    first = segments[0]
    if first == "authStrategies" and len(segments) >= 2:
        return "Auth · " + _humanize(segments[1])
    if counts.get(first, 0) < 4:
        return "Réglages avancés"
    return _GROUP_LABELS.get(first, _humanize(first))


def _is_secret(path):
    """Un champ dont le nom indique une donnée confidentielle est masqué."""
    low = path.lower()
    return any(word in low for word in _SECRET_WORDS)


generated_fields = set()
_segment_counts = Counter(
    path.split(".")[1] for path, _, _ in all_scalars() if path.count(".") >= 2
)
_rows = []
for path, meta, kind in all_scalars():
    if path in fields or path in modules.OPTIONS:
        continue
    m = dict(meta)
    if kind == "union":
        m["union"] = True
        m["union_kinds"] = meta.get("type")
        m["type"] = "string"
    else:
        m["type"] = kind
    if m["type"] == "string" and _is_secret(path):
        m["secret"] = True
    _rows.append((_group_for(path, _segment_counts), path, m))
    name = path.split(".")[-1]
    if name not in choices and isinstance(meta.get("enum"), list) and meta["enum"]:
        choices[name] = {v: str(v) for v in meta["enum"] if v is not None}

# Les rubriques générées sont triées pour une navigation claire, après les
# rubriques manuelles et les extensions.
for group, path, m in sorted(_rows, key=lambda r: (r[0], r[1])):
    fields[path] = (tr(group), tr(_humanize(path.split(".")[-1])), m)
    generated_fields.add(path)

# Les identifiants des listes restent inchangés, seuls les libellés sont localisés.
choices = {
    name: {code: tr(label) for code, label in options.items()}
    for name, options in choices.items()
}
