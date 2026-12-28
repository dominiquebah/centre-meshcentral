"""Construit hors exécution la liste des options compatibles par version."""

import json, urllib.request, hashlib
from fields import core_fields, roots, Path
import modules

fields = {
    **core_fields,
    **{
        k: ("", label, modules.metadata(roots, k))
        for k, label in modules.OPTIONS.items()
    },
}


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
        for k, (_, _, m) in fields.items():
            try:
                item = (
                    props["settings"]
                    if k.startswith("s.")
                    else props["domains"]["additionalProperties"]
                )
                for bit in k.split(".")[1:]:
                    item = item["properties"][bit]
                if any(
                    item.get(a) != m.get(a)
                    for a in ("type", "minimum", "maximum", "default", "enum")
                ):
                    absent.append(k)
            except KeyError:
                absent.append(k)
        print(version, len(fields) - len(absent))
        out[version] = dict(
            source=url, sha256=hashlib.sha256(data).hexdigest(), exclude=absent
        )
    Path(__file__).with_name("versions.json").write_text(
        json.dumps(out, indent=2) + "\n"
    )


if __name__ == "__main__":
    main()
