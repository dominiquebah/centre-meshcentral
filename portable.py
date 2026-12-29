"""Assistant de connexion et client portable pour Python avec Tk.

Manager enregistre les profils et permet un test de connexion en lecture seule.
Console garde une copie de la cible. Une deuxième console peut donc travailler
sur un autre serveur sans modifier la première. Les réponses réseau passent
par une file. La boucle Tk reste seule responsable des mises à jour visuelles.
La commande --profiles ouvre le client GTK après sélection sur Linux.
"""

from languages import tr
import tkinter as tk
import languages
import updates
from update_window import UpdateWindow
from tkinter import ttk, messagebox
import os, sys, subprocess, threading, queue, webbrowser, json
from client import (
    profiles,
    load,
    save,
    validate,
    address,
    target_summary,
    matches,
    request,
    same,
    check,
    coerce_union,
    kind_of,
    type_label,
    base,
    fields,
    choices,
)


def run(win, work, done):
    """Isole le réseau du fil graphique et n’interroge Tk que sur ce dernier."""
    q = queue.Queue()

    def task():
        """Place le résultat réseau dans la file de la fenêtre."""
        try:
            q.put(work())
        except Exception:
            q.put(
                dict(
                    error=tr(
                        "Lecture impossible. Vérifiez OpenSSH, le réseau et le profil."
                    )
                )
            )

    def poll():
        """Attend la réponse sans bloquer la boucle Tk."""
        if q.empty():
            win.after(120, poll)
        else:
            done(q.get())

    threading.Thread(target=task, daemon=True).start()
    poll()


def banner(win, title, text):
    """Dessine l’en-tête commun aux fenêtres Tk."""
    bar = tk.Frame(win, bg="#102541", padx=22, pady=14)
    bar.pack(fill="x")
    tk.Label(
        bar, text=title, bg="#102541", fg="#64e3cb", font=("Helvetica", 16, "bold")
    ).pack(anchor="w")
    tk.Label(bar, text=text, bg="#102541", fg="white").pack(anchor="w")


class Manager:
    """Conserve les profils en dehors du dépôt. Une fenêtre ouverte garde sa cible."""

    def __init__(self, w):
        """Crée le gestionnaire et charge les profils locaux."""
        from theme import apply, fit, flow

        apply(w)
        w.title(tr("MeshCentral · Mes serveurs"))
        self.w = w
        w.protocol("WM_DELETE_WINDOW", self.close)
        panel = fit(w, 675, 655)
        banner(
            panel,
            tr("Mes serveurs"),
            tr("1   Connexion SSH       2   Détection       3   Ouverture"),
        )
        f = ttk.Frame(panel, padding=16)
        f.pack(fill="both", expand=True)
        self.vars = {}
        items = [
            ("name", tr("Nom du profil")),
            ("ssh", tr("Alias OpenSSH")),
            ("host", tr("Adresse DNS publique")),
            ("public", tr("Port public HTTPS")),
            ("protocol", tr("Contrôle local")),
            ("port", tr("Port local sur le serveur")),
            ("mode", "Installation"),
            ("target", tr("Service ou conteneur")),
            ("domain", tr("Domaine MeshCentral")),
            ("path", tr("config.json sur l’hôte")),
            ("package", tr("package.json de MeshCentral")),
            ("backup", tr("Dossier des sauvegardes")),
        ]
        # Les champs avancés restent accessibles sans surcharger le premier écran.
        self.tabs = ttk.Notebook(f)
        self.tabs.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        pages = []
        for title in (tr("  Connexion  "), tr("  Service et chemins  ")):
            page = ttk.Frame(self.tabs, padding=10)
            page.columnconfigure(1, weight=1)
            pages.append(page)
            self.tabs.add(page, text=title)
        for i, (k, title) in enumerate(items):
            page = pages[i // 6]
            i = i % 6
            v = self.vars[k] = tk.StringVar()
            ttk.Label(page, text=title).grid(
                row=i, column=0, sticky="w", pady=3, padx=5
            )
            opts = {
                "name": list(profiles()),
                "protocol": ["http", "https"],
                "mode": ["auto", "systemd", "docker"],
            }
            if k in opts:
                e = ttk.Combobox(
                    page,
                    textvariable=v,
                    values=opts[k],
                    width=36,
                    state="normal" if k == "name" else "readonly",
                )
                if k == "name":
                    self.names = e
                    e.bind("<<ComboboxSelected>>", lambda _: self.select())
            else:
                e = ttk.Entry(page, textvariable=v, width=38)
            e.grid(row=i, column=1, sticky="ew", pady=3)
        f.columnconfigure(1, weight=1)
        self.status = ttk.Label(f, text=tr("Prêt à tester"))
        self.status.grid(row=10, column=0, columnspan=2, sticky="w")
        self.info = tk.StringVar()
        ttk.Label(f, textvariable=self.info, wraplength=530, justify="left").grid(
            row=12, column=0, columnspan=2, sticky="w", pady=10
        )
        actions = ttk.Frame(f)
        actions.grid(row=13, column=0, columnspan=2, sticky="ew")
        for t, fn in [
            (tr("Nouveau"), self.clear),
            (tr("Tester"), self.probe),
            (tr("Enregistrer et ouvrir"), self.launch),
            (tr("Démo"), lambda: Console(w, None, tr("Démonstration"))),
        ]:
            ttk.Button(
                actions,
                text=t,
                command=fn,
                style="Primary.TButton"
                if t == tr("Enregistrer et ouvrir")
                else "TButton",
            ).pack(side="left", padx=3)
        flow(actions)
        ttk.Label(f, text=tr("Outils"), foreground="#536982").grid(
            row=14, column=0, columnspan=2, sticky="w", pady=(10, 2)
        )
        upgrade = ttk.Button(
            f, text=tr("Mises à jour"), command=lambda: UpdateWindow(tk.Toplevel(w))
        )
        upgrade.grid(row=15, column=0)
        ttk.Button(
            f,
            text=tr("Catalogue et extensions"),
            command=lambda: subprocess.Popen(
                [sys.executable, str(base / "explorer.py")]
            ),
        ).grid(row=15, column=1)
        from assistance import show

        ttk.Button(
            f,
            text=tr("Aide et contact · Dominique BAH"),
            command=lambda: show(tk.Toplevel(w)),
        ).grid(row=16, column=0, columnspan=2, pady=(8, 0))
        ttk.Button(
            f, text="FR / EN · " + languages.SWITCH, command=self.switch_language
        ).grid(row=17, column=0, columnspan=2, pady=(8, 0))
        if profiles() and os.getenv("CENTRE_MESH_DEMO") != "1":
            run(
                w,
                updates.notice,
                lambda new: (
                    upgrade.configure(text=tr("● Mise à jour disponible"))
                    if new is True
                    else None
                ),
            )
        self.clear()
        if profiles():
            self.names.current(0)
            self.select()

    def switch_language(self):
        """Préserve les autres fenêtres et avertit avant de recharger le profil."""
        title = tr("Changement de langue")
        if any(isinstance(c, tk.Toplevel) for c in self.w.winfo_children()):
            return messagebox.showinfo(
                title,
                tr(
                    "Fermez les autres fenêtres et enregistrez votre profil avant de changer de langue."
                ),
                parent=self.w,
            )
        if not messagebox.askyesno(
            title,
            tr(
                "Rouvrir dans l’autre langue ? Les champs non enregistrés seront perdus."
            ),
            parent=self.w,
        ):
            return
        try:
            languages.save(languages.OTHER)
            subprocess.Popen(
                [sys.executable, str(base / "portable.py"), *sys.argv[1:]],
                env={**os.environ, "CENTRE_MESH_LANG": languages.OTHER},
            )
        except OSError as exc:
            return messagebox.showerror(title, str(exc), parent=self.w)
        self.w.destroy()

    def close(self):
        """Préserve les fenêtres de serveur ouvertes."""
        for child in list(self.w.winfo_children()):
            if isinstance(child, tk.Toplevel):
                child.lift()
                return messagebox.showinfo(
                    tr("Sessions ouvertes"),
                    tr("Fermez les fenêtres des serveurs avant de quitter."),
                    parent=child,
                )
        self.w.destroy()

    def clear(self):
        """Prépare un formulaire de nouveau profil."""
        for k, v in self.vars.items():
            v.set(dict(public=443, protocol="http", mode="auto", port=4430).get(k, ""))
        self.tabs.select(0)
        self.status.configure(text=tr("Nouveau profil"))
        self.info.set(
            tr(
                "Utilisez un alias SSH existant. Cliquez sur Tester pour détecter le service ou ouvrez le second onglet pour préciser les chemins."
            )
        )

    def select(self):
        """Charge les paramètres du profil sélectionné."""
        name = self.names.get()
        self.clear()
        try:
            c = load(name)
        except Exception:
            return self.info.set(
                tr("Profil illisible. Corrigez les valeurs avant de l’enregistrer.")
            )
        self.status.configure(text=tr("Profil local · ") + name)
        self.vars["name"].set(name)
        for k, v in c.items():
            if k in self.vars:
                self.vars[k].set(v)

    def data(self):
        """Extrait et valide les champs du formulaire."""
        return validate(
            {k: v.get().strip() for k, v in self.vars.items() if k != "name"}
        )

    def probe(self):
        """Détecte la cible en lecture seule."""
        try:
            c = self.data()
        except ValueError as e:
            return self.info.set(str(e))
        self.info.set(tr("Détection en lecture seule…"))

        def done(d):
            """Actualise les champs à partir du diagnostic de connexion."""
            try:
                if c != self.data():
                    return self.info.set(tr("Profil modifié. Relancez le test."))
            except ValueError:
                return self.info.set(tr("Vérifiez les ports."))
            if "error" in d:
                return self.info.set(d["error"])
            detail = d["detail"]
            for k, v in detail.items():
                self.vars[k].set(v)
            self.tabs.select(1)
            status = (
                tr("service joignable") if d["ok"] else tr("contrôle local en échec")
            )
            self.info.set(
                f"MeshCentral {d['version']} · {status} · "
                + (
                    (str(len(d["available"])) + tr(" réglages"))
                    if d["known"]
                    else tr("lecture seule")
                )
            )

        run(self.w, lambda: request(c), done)

    def launch(self):
        """Enregistre le profil et ouvre la console adaptée."""
        name = self.names.get().strip()
        try:
            c = self.data()
            if (
                name in profiles()
                and c != load(name)
                and not messagebox.askyesno(
                    tr("Modifier le profil"),
                    (tr("Remplacer les paramètres de ") + str(name) + " ?"),
                )
            ):
                return
            save(name, c)
        except (ValueError, OSError) as exc:
            return self.info.set(str(exc))
        self.names["values"] = list(profiles())
        if "--profiles" in sys.argv and sys.platform.startswith("linux"):
            subprocess.Popen(
                [sys.executable, str(base / "app.py")],
                env={
                    **os.environ,
                    "CENTRE_MESH_PROFILE": name,
                    "CENTRE_MESH_DEMO": "0",
                },
            )
        else:
            Console(self.w, c, name)


class Console:
    """Tableau portable avec aperçu des différences avant toute écriture."""

    def __init__(self, parent, c, name):
        """Construit le tableau pour un profil fixe."""
        self.c = c
        self.w = w = tk.Toplevel(parent)
        w.title("MeshCentral · " + name)
        from theme import fit, flow, scale

        panel = fit(w, 960, 650)
        banner(
            panel, name, address(c) if c else tr("Données fictives · aucune écriture")
        )
        self.busy = False
        self.pending = {}
        self.d = {}
        w.protocol("WM_DELETE_WINDOW", self.close)
        top = ttk.Frame(panel, padding=10)
        top.pack(fill="x")
        self.status = tk.StringVar()
        ttk.Label(top, textvariable=self.status).pack(side="left")
        if c:
            ttk.Button(
                top, text=tr("Console web"), command=lambda: webbrowser.open(address(c))
            ).pack(side="right")
        ttk.Button(top, text=tr("Actualiser"), command=self.refresh).pack(side="right")
        self.history = ttk.Combobox(top, state="readonly", width=23)
        self.history.pack(side="right", padx=4)
        self.history_map = {}
        self.history.bind("<<ComboboxSelected>>", self.pick_history)
        filterbar = ttk.Frame(panel, padding=8)
        filterbar.pack(fill="x")
        self.group = ttk.Combobox(
            filterbar,
            state="readonly",
            values=[tr("Toutes les rubriques")]
            + list(dict.fromkeys(x[0] for x in fields.values())),
            width=26,
        )
        self.group.current(0)
        self.group.pack(side="left")
        self.group.bind("<<ComboboxSelected>>", lambda _: self.draw())
        self.query = tk.StringVar()
        self.query.trace_add("write", lambda *_: self.draw())
        ttk.Label(filterbar, text=tr("   Recherche   ")).pack(side="left")
        ttk.Entry(filterbar, width=6, textvariable=self.query).pack(
            side="left", fill="x", expand=True
        )
        ttk.Button(filterbar, text=tr("Effacer"), command=self.clear_filters).pack(
            side="left"
        )
        bottom = ttk.Frame(panel, padding=10)
        bottom.pack(side="bottom", fill="x")
        self.count = tk.StringVar()
        ttk.Label(bottom, textvariable=self.count).pack(side="left")
        for t, fn in [
            (
                tr("Vérifier et appliquer") if c else tr("Voir les changements"),
                self.apply,
            ),
            (tr("Annuler"), self.reset),
            (tr("Modifier"), self.edit),
        ]:
            ttk.Button(bottom, text=t, command=fn).pack(side="right")
        flow(bottom)
        flow(top)
        self.table = t = ttk.Treeview(
            panel,
            height=4,
            columns=("section", "field", "value"),
            show="headings",
            selectmode="browse",
        )
        for k, l, width in zip(
            t["columns"],
            [tr("Rubrique"), tr("Paramètre"), tr("Valeur")],
            [round(172 * scale(w)), round(410 * scale(w)), round(275 * scale(w))],
        ):
            t.heading(k, text=l)
            t.column(k, width=width)
        t.tag_configure("changed", background="#bcf5e8", foreground="#113548")
        t.bind("<Double-1>", lambda _: self.edit())
        t.bind("<Return>", lambda _: self.edit())
        horizontal = ttk.Scrollbar(panel, orient="horizontal", command=t.xview)
        horizontal.pack(side="bottom", fill="x")
        t.configure(xscrollcommand=horizontal.set)
        for col, minimum in zip(t["columns"], (160, 320, 175)):
            t.column(col, minwidth=minimum)
        scroll = ttk.Scrollbar(panel, command=t.yview)
        scroll.pack(side="right", fill="y")
        t.configure(yscrollcommand=scroll.set)
        t.pack(fill="both", expand=True, padx=10)
        self.refresh()

    def close(self):
        """Vérifie les opérations et les modifications avant fermeture."""
        if not self.busy and (
            not self.pending
            or messagebox.askyesno(
                tr("Quitter"), tr("Abandonner les changements ?"), parent=self.w
            )
        ):
            self.w.destroy()

    def refresh(self, **args):
        """Relit les valeurs ou prévisualise une sauvegarde."""
        if self.busy:
            return
        if (
            self.pending
            and not args.get("changes")
            and not messagebox.askyesno(
                tr("Recharger"), tr("Abandonner les modifications ?"), parent=self.w
            )
        ):
            return
        self.busy = True
        self.status.set(tr("Opération en cours…"))

        def done(d):
            """Réconcilie le relevé du serveur et les changements proposés."""
            self.busy = False
            if "error" in d:
                self.d = {}
                self.status.set(tr("État à vérifier"))
                self.draw()
                return messagebox.showerror(tr("Serveur"), d["error"], parent=self.w)
            self.d = d
            self.pending = {}
            legacy = d.get("legacy", [])
            self.history_map = {
                tr("Copie ancienne d'origine inconnue · ") + x: x for x in legacy
            }
            self.history["values"] = d["history"] + list(self.history_map)
            self.history.set(tr("Historique"))
            if d.get("preview") is not None:
                for k in d["available"]:
                    v = d["preview"].get(k)
                    if (
                        not fields[k][2].get("secret")
                        and self.allowed(k, v)
                        and v != d["values"].get(k)
                    ):
                        self.pending[k] = v
            if d.get("ignored"):
                messagebox.showinfo(
                    tr("Paramètres ignorés"),
                    tr(
                        "Certains paramètres de la sauvegarde sont incompatibles avec la configuration actuelle et ont été ignorés."
                    ),
                    parent=self.w,
                )
            self.status.set(
                d["version"]
                + " · "
                + (
                    tr("Démonstration")
                    if not self.c
                    else tr("En ligne")
                    if self.ready()
                    else tr("Lecture seule")
                )
            )
            self.draw()
            if "changes" in args:
                messagebox.showinfo(
                    tr("Serveur"),
                    tr("Redémarrage et relecture terminés."),
                    parent=self.w,
                )
            if d.get("new_port") is not None:
                messagebox.showinfo(
                    tr("Port modifié"),
                    tr("Le port du serveur est désormais ")
                    + str(d["new_port"])
                    + tr(". Mettez à jour le profil avant la prochaine connexion."),
                    parent=self.w,
                )

        run(self.w, lambda: request(self.c, **args), done)

    def pick_history(self, _event=None):
        """Prévisualise la copie choisie, y compris une ancienne copie marquée."""
        label = self.history.get()
        self.refresh(preview=self.history_map.get(label, label))

    def ready(self):
        """Vérifie la disponibilité et la compatibilité du serveur."""
        return not self.busy and self.d.get("ok") and self.d.get("known", True)

    def allowed(self, k, v):
        """Vérifie les restrictions du champ pour la valeur proposée."""
        return not k.endswith((".companyName", ".serviceName"))

    def text(self, k, v):
        """Formate une valeur pour le tableau."""
        if v is None:
            return tr("Par défaut")
        if fields[k][2].get("secret"):
            return "••••"
        if type(v) == bool:
            return tr("Oui") if v else tr("Non")
        if isinstance(v, (list, dict)):
            return json.dumps(v, ensure_ascii=False)
        return choices.get(k.split(".")[-1], {}).get(v, str(v))

    def draw(self):
        """Applique la recherche et met en évidence les changements."""
        self.table.delete(*self.table.get_children())
        n = 0
        for k in self.d.get("available", fields if self.d else []):
            g, l, _ = fields[k]
            if self.group.current() and self.group.get() != g:
                continue
            if not matches(self.query.get(), k, g, l):
                continue
            v = self.pending.get(k, self.d["values"].get(k))
            self.table.insert(
                "",
                "end",
                iid=k,
                values=(g, l, self.text(k, v)),
                tags=("changed",) if k in self.pending else (),
            )
            n += 1
        if n == 0 and self.query.get().strip():
            self.count.set(tr("Aucun résultat. Effacez les filtres pour tout afficher."))
        else:
            self.count.set(
                str(n)
                + tr(" réglage(s) · ")
                + str(len(self.pending))
                + tr(" modification(s) · Double-clic pour modifier")
            )

    def clear_filters(self):
        """Réinitialise la recherche et la rubrique."""
        self.query.set("")
        self.group.current(0)
        self.draw()

    def edit(self):
        """Ouvre le contrôle adapté au type du paramètre."""
        if not self.ready() or not self.table.selection():
            return
        k = self.table.selection()[0]
        _, title, m = fields[k]
        old = self.d["values"].get(k)
        v = self.pending.get(k, old)
        if k.endswith((".companyName", ".serviceName")):
            return messagebox.showinfo(title, tr("Lecture seule"), parent=self.w)
        secret = bool(m.get("secret"))
        opts = choices.get(k.split(".")[-1]) or (
            [True, False] if m["type"] == "boolean" else None
        )
        if opts and not secret and old is not None and old not in opts:
            return messagebox.showinfo(
                title, tr("Valeur non modifiable dans cette vue."), parent=self.w
            )
        win = tk.Toplevel(self.w)
        win.title(title)
        win.transient(self.w)
        win.grab_set()
        from theme import fit

        panel = fit(win, 555, 215)
        ttk.Label(panel, text=title + "\n" + k, padding=14).pack()
        kind_combo = None
        kinds = []
        if m.get("union") and not secret:
            kinds = m.get("union_kinds") or []
            kind_combo = ttk.Combobox(
                panel,
                state="readonly",
                values=[type_label(x) for x in kinds],
                width=12,
            )
            kind_combo.current(
                kinds.index(kind_of(v)) if kind_of(v) in kinds else 0
            )
            kind_combo.pack(padx=18, pady=(0, 4), anchor="w")
        if opts and not secret:
            vals = [x for x in [None, *opts] if x == old or self.allowed(k, x)]
            e = ttk.Combobox(
                panel,
                state="readonly",
                values=[self.text(k, x) for x in vals],
                width=38,
            )
            e.current(vals.index(v) if v in vals else 0)
        else:
            e = ttk.Entry(panel, width=45, show="•" if secret else "")
            e.insert(0, "" if (secret or v is None) else (json.dumps(v) if isinstance(v, (list, dict, bool)) else str(v)))
        e.pack(padx=18, fill="x")
        e.focus_set()

        def commit():
            """Convertit la saisie et mémorise uniquement la différence."""
            if secret:
                value = e.get() or None
                if value is None or value == old:
                    self.pending.pop(k, None)
                else:
                    self.pending[k] = value
                win.destroy()
                self.draw()
                return
            value = vals[e.current()] if opts else e.get() or None
            if value is not None and m["type"] == "integer":
                try:
                    value = int(value)
                except ValueError:
                    return messagebox.showerror(title, tr("Entier attendu"), parent=win)
            if value is not None and m["type"] == "number":
                try:
                    value = float(value)
                except ValueError:
                    return messagebox.showerror(title, tr("Nombre attendu"), parent=win)
            if m.get("union") and isinstance(value, str):
                kind = kinds[kind_combo.current()] if kind_combo else None
                value = coerce_union(value, kind)
            if same(value, old):
                self.pending.pop(k, None)
            elif self.allowed(k, value):
                self.pending[k] = value
            win.destroy()
            self.draw()

        win.bind("<Escape>", lambda event: win.destroy())
        win.bind("<Return>", lambda event: commit())
        ttk.Button(panel, text=tr("Valider"), command=commit).pack(pady=12)

    def reset(self):
        """Abandonne les changements locaux."""
        if not self.busy:
            self.pending = {}
            self.draw()

    def apply(self):
        """Valide et confirme les différences avant écriture."""
        if not self.ready() or not self.pending:
            return
        try:
            check(self.d["values"], self.pending)
        except ValueError as e:
            return messagebox.showerror(tr("Vérification"), str(e), parent=self.w)
        diff = "\n".join(
            fields[k][1]
            + " · "
            + self.text(k, self.d["values"].get(k))
            + " → "
            + self.text(k, v)
            for k, v in self.pending.items()
        )
        if not self.c:
            return messagebox.showinfo(
                tr("Simulation locale"),
                diff + tr("\n\nAucune modification ne sera envoyée."),
                parent=self.w,
            )
        if messagebox.askyesno(
            tr("Sauvegarde et redémarrage"),
            target_summary(self.c, self.d, self.pending)
            + tr("\nLes sessions seront interrompues. Appliquer ?\n")
            + diff,
            parent=self.w,
        ):
            self.refresh(changes=dict(self.pending), hash=self.d["hash"])


if __name__ == "__main__":
    root = tk.Tk()
    Manager(root)
    root.mainloop()
