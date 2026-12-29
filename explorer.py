"""Explorateur local du schéma et gestion des extensions, sans connexion au serveur."""

from languages import tr, LANG
import csv, json, sys, os, subprocess
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from fields import fields, core_fields, roots, generated_fields
import modules, updates


def inventory(doc):
    """Parcourt les propriétés, les tableaux et les modèles dynamiques du schéma.
    Le domaine par défaut référence le modèle commun, compté une seule fois.
    """

    def visit(node, path, kind):
        """Parcourt un nœud et ses descendants avec leurs chemins complets."""
        if path:
            yield path, kind, node
        for key, child in node.get("properties", {}).items():
            yield from visit(child, path + "." + key if path else key, tr("Propriété"))
        for key, child in node.get("patternProperties", {}).items():
            yield from visit(
                child, (path + "." if path else "") + "{" + key + "}", tr("Motif")
            )
        for key, suffix, label in [
            ("items", "[]", tr("Élément")),
            ("additionalProperties", ".*", tr("Modèle")),
        ]:
            child = node.get(key)
            if isinstance(child, dict):
                yield from visit(child, path + suffix, label)

    return list(visit(doc, "", ""))


def rows():
    """Produit des métadonnées publiques, sans charger de profil ni de valeurs du VPS."""
    doc = json.loads((modules.BASE / "schema.json").read_bytes())
    for path, kind, m in inventory(doc):
        k = (
            path.replace("settings.", "s.", 1)
            if path.startswith("settings.")
            else (
                path.replace("domains.*.", "d.", 1)
                if path.startswith("domains.*.")
                else ""
            )
        )
        status = tr("Référence")
        if k in fields:
            status = (
                tr("Formulaire")
                if (k in core_fields or k in generated_fields)
                else "Extension"
            )
            if k.endswith((".companyName", ".serviceName")):
                status = tr("Lecture seule")
        elif k in modules.OPTIONS:
            status = tr("Disponible")
        t = m.get("type", tr("Référence") if "$ref" in m else "—")
        if isinstance(t, list):
            t = " / ".join(t)
        name = fields[k][1] if k in fields else modules.OPTIONS.get(k, "")
        yield (path, t, status, kind, name)


def export(path, data):
    """Exporte les lignes visibles au format CSV lisible dans un tableur."""
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(
            [tr("Chemin"), tr("Type JSON"), tr("Accès"), "Structure", tr("Libellé")]
        )
        writer.writerows(data)


class Explorer:
    """Les changements d’extension sont locaux et prennent effet à la réouverture."""

    def __init__(self, w):
        """Construit les onglets du catalogue et du gestionnaire."""
        from theme import apply, fit, flow

        apply(w)
        self.w = w
        w.title(tr("MeshCentral · Catalogue et extensions"))
        panel = fit(w, 1010, 650)
        title = tk.Label(
            panel,
            text=tr("Catalogue et extensions    ·    MeshCentral ") + updates.REFERENCE,
            bg="#102541",
            fg="#72edda",
            font=("Helvetica", 16, "bold"),
            padx=20,
            pady=16,
            anchor="w",
        )
        title.pack(fill="x")
        tabs = ttk.Notebook(panel)
        tabs.pack(fill="both", expand=True, padx=12, pady=12)
        self.data = sorted(
            rows(), key=lambda row: (row[2] == tr("Référence"), row[0].casefold())
        )
        index = ttk.Frame(tabs, padding=12)
        tabs.add(index, text=tr("  Catalogue du schéma  "))
        packs = ttk.Frame(tabs, padding=12)
        tabs.add(packs, text="  Extensions  ")
        top = ttk.Frame(index)
        top.pack(fill="x")
        self.query = tk.StringVar()
        self.status = tk.StringVar(value=tr("Tous les accès"))
        ttk.Label(top, text=tr("Rechercher  ")).pack(side="left")
        ttk.Entry(top, width=5, textvariable=self.query).pack(
            side="left", expand=True, fill="x"
        )
        ttk.Combobox(
            top,
            textvariable=self.status,
            values=[tr("Tous les accès"), *sorted({r[2] for r in self.data})],
            state="readonly",
            width=17,
        ).pack(side="left", padx=8)
        ttk.Button(top, text=tr("Exporter en CSV"), command=self.download).pack(
            side="right"
        )
        flow(top)
        self.count = tk.StringVar()
        ttk.Label(index, textvariable=self.count).pack(anchor="w", pady=8)
        ttk.Label(
            index,
            text=tr(
                "Référence = documentation uniquement. Disponible = option proposée aux extensions.\nLe catalogue décrit la version de référence. Les formulaires s’adaptent à chaque serveur."
            ),
            wraplength=870,
        ).pack(side="bottom", anchor="w", pady=8)
        self.table = self.grid(
            index,
            [
                tr("Chemin dans le schéma"),
                "Type",
                tr("Accès"),
                "Structure",
                tr("Libellé français"),
            ],
            [335, 100, 105, 90, 270],
        )
        for v in (self.query, self.status):
            v.trace_add("write", self.filter)
        self.filter()
        ttk.Label(
            packs,
            text=tr(
                "Les extensions ajoutent des rubriques sans exécuter de code externe. Fermez puis rouvrez le Centre pour appliquer les changements."
            ),
            wraplength=840,
        ).pack(anchor="w", pady=8)
        buttons = ttk.Frame(packs)
        buttons.pack(side="bottom", fill="x")
        for name, fn in [
            (tr("Activer / désactiver"), self.toggle),
            (tr("Ouvrir mon dossier"), self.folder),
            (tr("Actualiser"), self.reload),
            (
                tr("Guide des extensions"),
                lambda: self.open(
                    modules.BASE
                    / ("EXTENSIONS.en.md" if LANG == "en" else "EXTENSIONS.md")
                ),
            ),
        ]:
            ttk.Button(buttons, text=name, command=fn).pack(side="left", padx=3)
        self.info = tk.StringVar()
        ttk.Label(packs, textvariable=self.info, wraplength=840).pack(
            side="bottom", pady=15, anchor="w"
        )
        self.packages = self.grid(
            packs,
            [tr("Rubrique"), tr("Origine"), tr("État"), tr("Champs"), tr("Fichier")],
            [230, 130, 130, 85, 270],
        )
        self.packages.bind("<<TreeviewSelect>>", self.detail)
        flow(buttons)
        self.reload()

    def grid(self, parent, labels, widths):
        """Crée une liste avec défilement dans les deux directions."""
        from theme import scale

        zoom = scale(self.w)
        widths = [round(x * zoom) for x in widths]
        frame = ttk.Frame(parent)
        frame.pack(fill="both", expand=True)
        t = ttk.Treeview(
            frame, height=4, columns=labels, show="headings", selectmode="browse"
        )
        for col, width in zip(labels, widths):
            t.heading(col, text=col, anchor="w")
            t.column(col, width=width, minwidth=width)
        y = ttk.Scrollbar(frame, orient="vertical", command=t.yview)
        x = ttk.Scrollbar(frame, orient="horizontal", command=t.xview)
        t.configure(yscrollcommand=y.set, xscrollcommand=x.set)
        y.pack(side="right", fill="y")
        x.pack(side="bottom", fill="x")
        t.pack(fill="both", expand=True)
        return t

    def filter(self, *_):
        """Actualise les résultats et le compteur de l’export."""
        self.table.delete(*self.table.get_children())
        from client import matches

        q = self.query.get().strip()
        self.visible = [
            r
            for r in self.data
            if (self.status.get() in (tr("Tous les accès"), r[2])) and matches(q, *r)
        ]
        self.table.tag_configure("pair", background="#f2f7fc")
        for i, r in enumerate(self.visible):
            self.table.insert("", "end", values=r, tags=("pair",) if i % 2 else ())
        self.count.set(
            (
                str(len(self.visible))
                + " / "
                + str(len(self.data))
                + tr(" entrées du schéma   ·   ")
                + str(len(fields))
                + tr(" champs dans les formulaires de cette session")
            )
        )

    def download(self):
        """Demande la destination du CSV et traite les erreurs de fichier."""
        path = filedialog.asksaveasfilename(
            parent=self.w,
            defaultextension=".csv",
            initialfile="catalogue-meshcentral.csv",
        )
        if path:
            try:
                export(path, self.visible)
            except OSError as exc:
                messagebox.showerror(tr("Export impossible"), str(exc), parent=self.w)

    def reload(self):
        """Relit les manifestes sans toucher aux formulaires ouverts."""
        self.packages.delete(*self.packages.get_children())
        self.items = modules.discover(roots, {v[0] for v in core_fields.values()})
        for i, row in enumerate(self.items):
            m = row.get("manifest", {})
            status = (
                tr("Erreur")
                if row["error"]
                else tr("Activée")
                if row["enabled"]
                else tr("Désactivée")
            )
            self.packages.insert(
                "",
                "end",
                iid=str(i),
                values=(
                    m.get("title", "—"),
                    tr("Personnelle") if row["local"] else tr("Intégrée"),
                    status,
                    len(m.get("fields", [])),
                    row["path"].name,
                ),
            )
        self.info.set(
            tr(
                "Sélectionnez une rubrique pour lire sa description ou le détail d’une erreur."
            )
        )

    def selected(self):
        """Retourne le paquet sélectionné ou aucune valeur."""
        sel = self.packages.selection()
        if sel:
            return self.items[int(sel[0])]

    def detail(self, *_):
        """Explique la rubrique ou affiche son erreur de validation."""
        row = self.selected()
        if row:
            self.info.set(row["error"] or row["manifest"]["help"])

    def toggle(self):
        """Inverse le choix local pour la prochaine ouverture."""
        row = self.selected()
        if row and "manifest" in row:
            try:
                modules.toggle(
                    row["manifest"]["id"], not (row["enabled"] or row["error"])
                )
            except OSError as exc:
                return messagebox.showerror("Extensions", str(exc), parent=self.w)
            self.reload()

    def folder(self):
        """Crée puis affiche le dossier des extensions personnelles."""
        folder = modules.HOME / "extensions"
        folder.mkdir(parents=True, exist_ok=True)
        self.open(folder)

    def open(self, path):
        """Ouvre le guide ou le dossier dans l’application système."""
        try:
            if sys.platform == "win32":
                os.startfile(path)
            else:
                subprocess.Popen(
                    ["open" if sys.platform == "darwin" else "xdg-open", str(path)]
                )
        except OSError as exc:
            messagebox.showerror(tr("Ouverture impossible"), str(exc), parent=self.w)


if __name__ == "__main__":
    root = tk.Tk()
    Explorer(root)
    root.mainloop()
