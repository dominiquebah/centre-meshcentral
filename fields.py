"""Catalogue français correspondant au schéma MeshCentral 1.3.3.

Chaque entrée associe une clé technique à un triplet composé du titre de
rubrique, du libellé et des métadonnées du schéma officiel. Le préfixe s
désigne une option de serveur et d une option du domaine sélectionné.
Le catalogue de base est copié avant le chargement des extensions pour
pouvoir comparer les versions sans dépendre des extensions personnelles.
"""

import json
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

# Les identifiants des listes restent inchangés, seuls les libellés sont localisés.
choices = {
    name: {code: tr(label) for code, label in options.items()}
    for name, options in choices.items()
}
