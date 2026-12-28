"""Centre d’aide hors ligne. Les liens externes ne s’ouvrent que sur demande."""

from languages import tr, LANG
import tkinter as tk
from tkinter import ttk, messagebox
from tkinter.scrolledtext import ScrolledText
import json
from pathlib import Path
import webbrowser

BASE = Path(__file__).resolve().parent
VERSION = json.loads((BASE / "release.json").read_bytes())["version"]
CONTACT = "https://www.dominiquebah.fr/contact.php"
EMAIL = "dominiquebah@orange.fr"
COORDONNEES = (
    tr(
        "Dominique BAH · Entreprise individuelle\n55 avenue Jean Jaurès, 01000 Bourg-en-Bresse, France\nTéléphone et WhatsApp   +33 7 49 02 42 41\nDu lundi au samedi, de 9 h à 19 h, heure de Paris\n"
    )
    + str(EMAIL)
    + "\nhttps://www.dominiquebah.fr"
)
GUIDE = tr(
    "Prendre en main le Centre\n\n1. Essayez la démonstration. Dans Connexion, changez la durée d’inactivité puis choisissez Annuler. La démonstration ne contacte aucun serveur MeshCentral.\n\n2. Dans Serveurs, créez un profil par installation. Renseignez un alias SSH existant et le nom DNS public. Le port du contrôle local est celui du service sur l’hôte ou le port interne du conteneur Docker.\n\n3. Cliquez sur Tester. Vérifiez le service, le chemin du fichier et le domaine détectés avant d’enregistrer le profil. Le domaine principal correspond à un champ vide.\n\n4. Recherchez un réglage. Une modification de portée Serveur concerne tous les domaines. La portée Domaine limite le changement au domaine sélectionné.\n\n5. Relisez le récapitulatif. Confirmer provoque une sauvegarde et un redémarrage du service, ce qui interrompt les sessions. Prévoyez un créneau de maintenance.\n\n6. Dans Historique, sélectionnez une sauvegarde. Vérifiez les différences avant de valider la restauration des champs pris en charge.\n\nDépannage\n\nServeur inaccessible · vérifiez la connexion SSH sans saisie interactive, la clé d’hôte, les droits et la présence de Python 3 et curl sur l’hôte.\n\nLecture seule · vérifiez le port, le protocole et la version détectée. Dans Mises à jour, examinez les différences du schéma avant toute activation.\n\nErreur après redémarrage · vérifiez le service et relisez le fichier actif avant toute nouvelle écriture. Si un autre programme a changé le fichier, le Centre conserve cette intervention.\n\nNe communiquez jamais vos identifiants, fichiers de configuration ou clés SSH dans une demande de support."
)


def show(w):
    """Affiche les instructions, les coordonnées publiques et le texte de la licence."""
    from theme import apply, fit, flow

    apply(w)
    w.title(tr("Centre de contrôle MeshCentral · Aide et contact"))
    panel = fit(w, 740, 575)
    header = tk.Frame(panel, bg="#102541", padx=24, pady=17)
    header.pack(fill="x")
    tk.Label(
        header,
        text=tr("Centre de contrôle MeshCentral"),
        font=("Helvetica", 17, "bold"),
        bg="#102541",
        fg="#72edda",
    ).pack(anchor="w")
    tk.Label(
        header,
        text=(
            "Version "
            + str(VERSION)
            + tr("    ·    Dominique BAH    ·    Projet indépendant")
        ),
        bg="#102541",
        fg="white",
    ).pack(anchor="w")
    tabs = ttk.Notebook(panel)
    tabs.pack(fill="both", expand=True, padx=15, pady=15)
    for title, content in [
        (
            tr(" Accompagnement "),
            tr(
                "Besoin d’aide sur votre installation ?\n\nJe vous accompagne à distance pour installer le Centre, vérifier vos profils SSH et préparer une modification de votre serveur MeshCentral. Je propose aussi une prise en main pour votre équipe.\n\nLe logiciel est libre. L’accompagnement est une prestation facultative sur devis.\n\n"
            )
            + COORDONNEES
            + tr(
                "\n\nPour une première demande, indiquez votre système, votre version de MeshCentral et l’objectif de l’intervention. N’envoyez aucun mot de passe."
            ),
        ),
        (tr(" Guide rapide "), GUIDE),
        (
            tr(" Licence MIT "),
            (BASE / ("LICENSE" if LANG == "en" else "LICENCE-FR.md")).read_text(
                encoding="utf-8"
            ),
        ),
    ]:
        page = ttk.Frame(tabs, padding=10)
        tabs.add(page, text=title)
        if title.startswith(tr(" Accompagnement")):
            footer = ttk.Frame(page)
            footer.pack(side="bottom", fill="x", pady=6)
            for label, url in [
                (tr("Demander un devis"), CONTACT),
                ("WhatsApp", "https://wa.me/33749024241"),
                (
                    tr("Écrire un e-mail"),
                    "mailto:" + EMAIL + tr("?subject=Accompagnement%20MeshCentral"),
                ),
            ]:
                ttk.Button(
                    footer, text=label, command=lambda url=url: webbrowser.open(url)
                ).pack(side="left", padx=2)

            def copy():
                """Copie uniquement les coordonnées professionnelles affichées."""
                w.clipboard_clear()
                w.clipboard_append(COORDONNEES)
                messagebox.showinfo("Contact", tr("Coordonnées copiées."), parent=w)

            ttk.Button(footer, text=tr("Copier"), command=copy).pack(side="right")
            flow(footer)
        body = ScrolledText(
            page,
            height=5,
            bg="#f6f9fd",
            fg="#152f4c",
            wrap="word",
            font=("Helvetica", 11),
            padx=16,
            pady=16,
            spacing3=4,
            relief="flat",
        )
        body.pack(fill="both", expand=True)
        body.insert("1.0", content)
        body.tag_configure(
            "heading", font=("Helvetica", 13, "bold"), foreground="#00675b"
        )
        body.tag_add("heading", "1.0", "1.end")
        body.configure(state="disabled")


if __name__ == "__main__":
    root = tk.Tk()
    show(root)
    root.mainloop()
