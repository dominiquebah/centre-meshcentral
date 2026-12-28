"""Contrat de chargement des extensions JSON du Centre.

Les manifestes regroupent des options connues et n’importent aucun module
Python. Les extensions distribuées sont examinées en premier. Les extensions
personnelles restent désactivées tant que leur identifiant n’a pas été choisi.
Le rapport de découverte garde une entrée par fichier, y compris les erreurs,
afin qu’un manifeste incorrect ne bloque pas le démarrage de l’interface.
"""

from languages import tr
import json
import re
import os
import tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parent
HOME = Path.home() / ".config/centre-mesh"
# Paramètres simples examinés pour les deux interfaces. Aucun chemin arbitraire.
OPTIONS = {
    "d.siteStyle": tr("Style de la page de connexion"),
    "d.nightMode": tr("Mode clair ou sombre"),
    "d.showModernUIToggle": tr("Laisser choisir entre interface moderne et classique"),
    "d.scrollToTop": tr("Bouton de retour en haut de page"),
    "d.mobileSite": tr("Site adapté aux mobiles"),
    "d.welcomePictureFullScreen": tr("Image de bienvenue en plein écran"),
    "s.nice404": tr("Page personnalisée pour les adresses introuvables"),
    "d.maxDeviceView": tr("Nombre maximal de postes affichés"),
    "d.deviceSearchBarServerAndClientName": tr(
        "Rechercher par nom affiché et nom système"
    ),
    "d.deviceSearchBarGroupName": tr("Inclure le groupe dans la recherche"),
    "d.showNotesPanel": tr("Afficher les notes du poste"),
    "d.collapseGroups": tr("Replier les groupes à l’ouverture"),
    "s.browserPing": tr("Vérifier la réponse du navigateur (secondes)"),
    "s.browserPong": tr("Envoyer un signal au navigateur (secondes)"),
    "s.compression": tr("Compresser les pages HTTP avec GZIP"),
    "s.allowHighQualityDesktop": tr("Autoriser une qualité d’image supérieure à 60 %"),
    "s.desktopMultiplex": tr("Partager un flux de bureau entre plusieurs navigateurs"),
    "d.minify": tr("Réduire la taille des pages web"),
    "d.userQuota": tr("Espace par utilisateur (Ko)"),
    "d.meshQuota": tr("Espace par groupe (Ko)"),
    "d.limits.MaxDevices": tr("Nombre maximal de postes"),
    "d.limits.MaxUserAccounts": tr("Nombre maximal de comptes"),
    "d.limits.MaxUserSessions": tr("Sessions utilisateur simultanées"),
    "d.limits.MaxAgentSessions": tr("Connexions d’agents simultanées"),
    "d.limits.MaxSingleUserSessions": tr("Sessions simultanées par utilisateur"),
    "d.userSessionIdleTimeout": tr("Inactivité avant déconnexion (minutes)"),
    "d.logoutOnIdleSessionTimeout": tr("Fermer la session à l’expiration du délai"),
    "s.sessionTime": tr("Durée du cookie de session (minutes)"),
}
ENUMS = {
    "siteStyle": {1: "Style 1", 2: "Style 2", 3: "Style 3"},
    "nightMode": {0: tr("Au choix"), 1: tr("Sombre"), 2: tr("Clair")},
}


def metadata(roots, key):
    """Résout une option du catalogue local et vérifie son type avant rendu."""
    node = roots[key[0]]
    for part in key.split(".")[1:]:
        node = node["properties"][part]
    if node.get("type") not in ("integer", "boolean"):
        raise ValueError(tr("Type non pris en charge"))
    return node


def parse(path):
    """Valide entièrement un manifeste avant son admission, sans effet partiel."""
    if path.is_symlink() or path.stat().st_size > 32768:
        raise ValueError(tr("Lien ou fichier trop volumineux"))
    m = json.loads(path.read_text(encoding="utf-8"))
    if (
        not isinstance(m, dict)
        or set(m) != {"api", "id", "title", "help", "fields"}
        or type(m["api"]) != int
        or m["api"] != 1
    ):
        raise ValueError(tr("Format attendu · API 1"))
    if not isinstance(m["id"], str) or not re.fullmatch(
        "[a-z][a-z0-9-]{0,40}", m["id"]
    ):
        raise ValueError(tr("Identifiant invalide"))
    for key, n in [("title", 28), ("help", 400)]:
        if (
            not isinstance(m[key], str)
            or not m[key].strip()
            or not m[key].isprintable()
            or len(m[key]) > n
        ):
            raise ValueError(tr("Texte invalide · ") + key)
    keys = m["fields"]
    if (
        not isinstance(keys, list)
        or not keys
        or not all(isinstance(k, str) and k in OPTIONS for k in keys)
    ):
        raise ValueError(tr("Option inconnue ou indisponible"))
    if len(set(keys)) != len(keys):
        raise ValueError(tr("Option répétée"))
    return m


def preferences():
    """Lit seulement les choix locaux d’activation."""
    try:
        state = json.loads((HOME / "modules.json").read_text(encoding="utf-8"))
        return state if isinstance(state, dict) else {}
    except (ValueError, OSError):
        return {}


def toggle(identifier, enabled):
    """Enregistre le choix pour le prochain démarrage par remplacement atomique."""
    HOME.mkdir(parents=True, exist_ok=True, mode=0o700)
    with tempfile.NamedTemporaryFile(dir=HOME, mode="w", delete=False) as t:
        json.dump({**preferences(), identifier: bool(enabled)}, t)
    os.replace(t.name, HOME / "modules.json")


def discover(roots, builtin_groups):
    """Les modules livrés sont prioritaires. Une erreur reste isolée au paquet."""
    state = preferences()
    seen = set()
    used = set()
    groups = set(builtin_groups)
    result = []
    for folder, default in [(BASE / "extensions", True), (HOME / "extensions", False)]:
        for path in sorted(folder.glob("*.json")):
            row = dict(path=path, enabled=False, error="", local=not default)
            result.append(row)
            try:
                m = parse(path)
                if m["id"] in seen:
                    raise ValueError(tr("Identifiant déjà utilisé"))
                seen.add(m["id"])
                if default:
                    m["title"] = tr(m["title"])
                    m["help"] = tr(m["help"])
                row["manifest"] = m
                if state.get(m["id"], default) is not True:
                    continue
                if m["title"] in groups:
                    raise ValueError(tr("Titre déjà utilisé"))
                conflict = used.intersection(m["fields"])
                if conflict:
                    raise ValueError(tr("Déjà actif · ") + ", ".join(sorted(conflict)))
                for k in m["fields"]:
                    metadata(roots, k)
                groups.add(m["title"])
                used.update(m["fields"])
                row["enabled"] = True
            except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
                row["error"] = str(exc)
    return result
