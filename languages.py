"""Traductions des textes du programme. Ne jamais traduire les valeurs du serveur.

La préférence est commune aux interfaces et aux processus auxiliaires. Un test
peut imposer la langue par CENTRE_MESH_LANG sans changer les réglages du poste.
"""

import json
import os
from pathlib import Path
import tempfile

FILE = Path.home() / ".config/centre-mesh/language.json"
ENGLISH = json.loads(Path(__file__).with_name("english.json").read_bytes())


def current():
    """Conserve le français sur les installations existantes sans préférence."""
    override = os.environ.get("CENTRE_MESH_LANG")
    if override in ("fr", "en"):
        return override
    try:
        if json.loads(FILE.read_bytes()).get("language") == "en":
            return "en"
    except (OSError, ValueError, AttributeError):
        pass
    return "fr"


LANG = current()
OTHER = "fr" if LANG == "en" else "en"
SWITCH = "Français" if LANG == "en" else "English"


def save(language):
    """Enregistre le choix sans toucher aux profils ni au dossier du logiciel."""
    if language not in ("fr", "en"):
        raise ValueError(language)
    FILE.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=FILE.parent, delete=False) as t:
        json.dump({"language": language}, t)
    os.replace(t.name, FILE)


def tr(text):
    """Conserve les espaces et les sauts de ligne ajoutés pour la mise en page."""
    if LANG != "en":
        return text
    key = text.strip()
    if key not in ENGLISH:
        return text
    return text.replace(key, ENGLISH[key], 1)
