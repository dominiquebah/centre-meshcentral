"""Construit hors exécution la liste des options compatibles par version."""

import json, urllib.request, hashlib
from pathlib import Path
from fields import all_scalars

# Toutes les feuilles scalaires du schéma de référence (1.3.3).
SCALARS = all_scalars()


def _same(ref, item, attr):
    """Compare un attribut de schéma en tolérant l'ordre des listes."""
    r = ref.get(attr)
    i = item.get(attr)
    if attr in ("type", "enum"):
        if attr == "enum" and (r is None) != (i is None):
            return False
        if r is None and i is None:
            return True
        r = r if isinstance(r, list) else [r]
        i = i if isinstance(i, list) else [i]
        return sorted(map(str, r)) == sorted(map(str, i))
    return r == i


def main():
    """Recompare les versions officielles puis produit la matrice de compatibilité."""
    out = {}
    for version in [
        "1.1.60",
        "1.2.0",
        "1.2.1",
        "1.2.2",
        "1.2.3",
        "1.2.4",
        "1.2.5",
        "1.2.6",
        "1.3.0",
        "1.3.1",
        "1.3.2",
        "1.3.3",
    ]:
        url = f"https://raw.githubusercontent.com/MeshCentral-org/MeshCentral/{version}/meshcentral-config-schema.json"
        data = urllib.request.urlopen(url, timeout=12).read()
        props = json.loads(data)["properties"]
        absent = []
        for path, ref, _ in SCALARS:
            try:
                item = (
                    props["settings"]
                    if path.startswith("s.")
                    else props["domains"]["additionalProperties"]
                )
                for bit in path.split(".")[1:]:
                    item = item["properties"][bit]
                if any(
                    not _same(ref, item, attr)
                    for attr in ("type", "minimum", "maximum", "default", "enum")
                ):
                    absent.append(path)
            except (KeyError, TypeError):
                absent.append(path)
        print(version, len(SCALARS) - len(absent))
        out[version] = dict(
            source=url, sha256=hashlib.sha256(data).hexdigest(), exclude=absent
        )
    Path(__file__).with_name("versions.json").write_text(
        json.dumps(out, indent=2) + "\n"
    )


if __name__ == "__main__":
    main()
