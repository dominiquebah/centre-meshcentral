"""Fenêtre commune aux clients GTK et Tk, sans droits sur le serveur."""

from languages import tr
import tkinter as tk
from tkinter import ttk, messagebox
from tkinter.scrolledtext import ScrolledText
import threading, queue, webbrowser
import updates as u


class UpdateWindow:
    """Fenêtre de comparaison des versions et de gestion du catalogue local."""

    def __init__(self, w):
        """Crée les contrôles de version et de restauration."""
        from theme import apply, fit, flow

        apply(w)
        self.w = w
        self.report = None
        self.link = None
        w.title(tr("Centre de contrôle · Mises à jour"))
        panel = fit(w, 770, 625)
        bar = tk.Frame(panel, bg="#102541", padx=22, pady=16)
        bar.pack(fill="x")
        tk.Label(
            bar,
            text=tr("Mises à jour"),
            font=("Helvetica", 18, "bold"),
            fg="#6ce2cc",
            bg="#102541",
        ).pack(anchor="w")
        tk.Label(
            bar,
            text=(
                tr("Application ")
                + str(u.RELEASE["version"])
                + tr("    ·    Schéma MeshCentral ")
                + str(u.REFERENCE)
                + tr("    ·    Aucun changement sur le serveur")
            ),
            fg="white",
            bg="#102541",
        ).pack(anchor="w")
        main = ttk.Frame(panel, padding=16)
        main.pack(fill="both", expand=True)
        prefs = u.preferences()
        self.auto = tk.BooleanVar(value=prefs["auto"])
        self.repo = tk.StringVar(value=prefs["repo"])
        ttk.Checkbutton(
            main,
            text=tr("Vérifier les versions sur GitHub au démarrage une fois par jour"),
            variable=self.auto,
            command=self.save,
        ).pack(anchor="w")
        ttk.Label(
            main,
            text=tr(
                "Dépôt GitHub public de l’application · facultatif, au format propriétaire/dépôt"
            ),
        ).pack(anchor="w", pady=(12, 3))
        row = ttk.Frame(main)
        row.pack(fill="x")
        ttk.Entry(row, width=7, textvariable=self.repo).pack(
            side="left", expand=True, fill="x"
        )
        ttk.Button(row, text=tr("Enregistrer"), command=self.save).pack(
            side="left", padx=4
        )
        self.search = ttk.Button(
            row, text=tr("Rechercher les mises à jour"), command=self.search_now
        )
        self.search.pack(side="right")
        self.state = tk.StringVar()
        ttk.Label(main, textvariable=self.state, wraplength=700).pack(
            anchor="w", pady=12
        )
        self.body = ScrolledText(
            main,
            height=4,
            wrap="word",
            bg="#f2f6fa",
            fg="#123351",
            font=("Helvetica", 11),
            padx=12,
            pady=10,
        )
        self.body.pack(fill="both", expand=True)
        actions = ttk.Frame(main)
        actions.pack(fill="x", pady=(12, 0))
        self.buttons = []
        for title, fn in [
            (tr("Activer le catalogue"), self.apply),
            (tr("Restaurer le précédent"), self.rollback),
            (tr("Voir la version GitHub"), self.open_release),
        ]:
            b = ttk.Button(actions, text=title, command=fn)
            b.pack(side="left", padx=3)
            self.buttons.append(b)
        flow(actions)
        self.summary()

    def summary(self, msg=""):
        """Affiche les catalogues actifs et réinitialise la sélection."""
        self.state.set(
            (
                tr("Catalogues actifs · ")
                + str(len(u.catalog()))
                + tr(" versions, jusqu’à ")
                + str(max(u.catalog(), key=u.version))
            )
        )
        self.show(
            msg
            + tr(
                "\n\nLa recherche compare le schéma officiel au catalogue livré avec cette application. Seuls les champs reconnus et inchangés peuvent être activés. Les autres restent en attente de validation.\n\nLa restauration concerne le catalogue local. Les mises à jour du logiciel se téléchargent depuis les publications GitHub."
            )
        )
        self.report = None
        self.link = None
        self.enable()

    def show(self, msg):
        """Remplace le texte du rapport en lecture seule."""
        self.body.configure(state="normal")
        self.body.delete("1.0", "end")
        self.body.insert("end", msg.strip())
        self.body.configure(state="disabled")

    def save(self):
        """Valide et enregistre le dépôt et la fréquence de recherche."""
        try:
            repo = u.repository(self.repo.get())
            u.store("preferences.json", dict(auto=self.auto.get(), repo=repo))
            self.state.set(tr("Préférences enregistrées sur ce poste."))
            return repo
        except (ValueError, OSError) as exc:
            messagebox.showerror(tr("Préférences"), str(exc), parent=self.w)

    def enable(self):
        """Active uniquement les opérations actuellement disponibles."""
        self.search.configure(state="normal")
        for b, ok in zip(
            self.buttons,
            [
                self.report is not None,
                u.read("previous.json", None) is not None,
                self.link,
            ],
        ):
            b.configure(state="normal" if ok else "disabled")

    def search_now(self):
        """Lance le contrôle réseau sans bloquer la fenêtre."""
        repo = self.save()
        if repo is None:
            return
        self.report = None
        self.link = None
        for b in self.buttons + [self.search]:
            b.configure(state="disabled")
        self.state.set(
            tr("Consultation des publications stables et du schéma officiel…")
        )
        self.show(tr("Connexion à GitHub…"))
        q = queue.Queue()

        def work():
            """Télécharge les métadonnées et le schéma sur un fil secondaire."""
            info = {}
            try:
                info = u.check(True)
                q.put(
                    (
                        info,
                        u.inspect_schema(info["mesh"]) if info.get("mesh") else None,
                        "",
                    )
                )
            except Exception as exc:
                q.put((info, None, str(exc)))

        def poll():
            """Récupère le résultat sur le fil graphique."""
            if q.empty():
                self.w.after(100, poll)
                return
            self.finish(*q.get())

        threading.Thread(target=work, daemon=True).start()
        poll()

    def finish(self, info, r, error):
        """Présente les différences et prépare les actions autorisées."""
        lines = []
        if info.get("app"):
            newer = u.version(info["app"]) > u.version(u.RELEASE["version"])
            lines.append(
                (
                    tr("Nouvelle application disponible")
                    if newer
                    else tr("Application à jour")
                )
                + " · "
                + info["app"]
            )
            self.link = (
                "https://github.com/"
                + u.repository(info["repo"])
                + "/releases/tag/"
                + info["app"]
            )
        elif info.get("repo"):
            lines.append(
                tr("Application · dépôt inaccessible ou aucune publication stable.")
            )
        else:
            lines.append(
                tr("Application · dépôt GitHub à renseigner pour suivre ses versions.")
            )
        if r:
            v = r["tag"].lstrip("v")
            known = v in u.catalog()
            if not known and u.version(v) > u.version(u.REFERENCE):
                self.report = r
            lines.append(
                (
                    "MeshCentral "
                    + str(v)
                    + " · "
                    + str(len(u.fields) - len(r["exclude"]))
                    + tr(" champs compatibles sur ")
                    + str(len(u.fields))
                )
            )
            lines.append(
                tr("Version déjà prise en charge.")
                if known
                else tr("Activation locale possible après examen.")
            )
            lines.append(tr("\ns = serveur   ·   d = domaine"))
            for key, title in [
                ("added", tr("Ajouts")),
                ("removed", tr("Suppressions")),
                ("changed", tr("Modifications")),
                ("exclude", tr("Champs écartés")),
            ]:
                lines.append(f"\n{title} ({len(r[key])})")
                lines.extend("  • " + k for k in r[key])
            self.state.set(tr("Comparaison terminée avec le schéma ") + u.REFERENCE)
        else:
            self.state.set(
                tr("Schéma indisponible. Le catalogue local reste utilisable.")
            )
            lines.append(
                error or tr("Vérifiez votre connexion et la disponibilité de GitHub.")
            )
        self.show("\n".join(lines))
        self.enable()

    def apply(self):
        """Confirme puis active la compatibilité locale."""
        if self.report and messagebox.askyesno(
            tr("Activer"),
            (
                tr("Ajouter la compatibilité avec MeshCentral ")
                + str(self.report["tag"])
                + tr(" sur ce poste ?")
            ),
            parent=self.w,
        ):
            self.change(lambda: u.activate(self.report))

    def rollback(self):
        """Demande confirmation avant le retour au catalogue précédent."""
        if messagebox.askyesno(
            tr("Restauration"),
            tr("Revenir au catalogue précédent sur ce poste ?"),
            parent=self.w,
        ):
            self.change(u.restore)

    def change(self, fn):
        """Exécute une modification du catalogue et traite les erreurs."""
        try:
            fn()
        except (ValueError, OSError) as exc:
            return messagebox.showerror(tr("Catalogue"), str(exc), parent=self.w)
        self.summary(
            tr(
                "Catalogue enregistré. Actualisez les fenêtres des serveurs avant de modifier des réglages."
            )
        )

    def open_release(self):
        """Ouvre la publication dans le navigateur."""
        if self.link:
            webbrowser.open(self.link)


if __name__ == "__main__":
    root = tk.Tk()
    UpdateWindow(root)
    root.mainloop()
