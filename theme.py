"""Palette et contrôles du client portable.

Le thème est appliqué une fois par interpréteur Tk. Les menus déroulants
utilisent une liste native distincte. Ses couleurs sont spécifiées ensemble
pour que les options restent lisibles sur un bureau clair comme sombre.
"""

from tkinter import ttk, Canvas, font


def apply(window):
    """Harmonise les outils Tk sans modifier les préférences du système."""
    root = window._root()
    if getattr(root, "_centre_theme", False):
        return
    root._centre_theme = True
    style = ttk.Style(root)
    if "clam" in style.theme_names():
        style.theme_use("clam")
    paper = "#f3f6fb"
    ink = "#132d4f"
    green = "#006859"
    edge = "#c6d5e5"
    root.configure(background=paper)
    for option, value in {
        "background": "white",
        "foreground": ink,
        "selectBackground": green,
        "selectForeground": "white",
    }.items():
        root.option_add("*TCombobox*Listbox." + option, value)
    style.configure(
        ".",
        background=paper,
        foreground=ink,
        fieldbackground="white",
        bordercolor=edge,
        focuscolor=green,
    )
    style.configure(
        "TButton",
        background="#e2ebf5",
        foreground=ink,
        borderwidth=1,
        padding=(10, 6),
        relief="flat",
    )
    style.map(
        "TButton",
        background=[("active", "#cfe1f2")],
        foreground=[("disabled", "#69788c")],
    )
    style.configure("Primary.TButton", background=green, foreground="white")
    style.map(
        "Primary.TButton",
        background=[("disabled", "#647894"), ("active", "#075045")],
        foreground=[("disabled", "white")],
    )
    for name in ("TCombobox", "TEntry"):
        style.configure(
            name, padding=5, fieldbackground="white", foreground=ink, insertcolor=ink
        )
        style.map(
            name,
            fieldbackground=[("readonly", "white")],
            foreground=[("readonly", ink)],
            bordercolor=[("focus", green)],
        )
    style.configure("TNotebook.Tab", padding=(10, 7))
    style.map(
        "TNotebook.Tab",
        background=[("selected", ink)],
        foreground=[("selected", "white")],
    )
    style.configure(
        "Treeview",
        rowheight=max(29, font.nametofont("TkDefaultFont").metrics("linespace") + 8),
        background="white",
        fieldbackground="white",
        foreground=ink,
    )
    style.map(
        "Treeview", background=[("selected", green)], foreground=[("selected", "white")]
    )
    style.configure(
        "Treeview.Heading", background="#dae6f4", foreground=ink, padding=(5, 6)
    )


def scale(window):
    """Facteur d'échelle Tk (1.0, 1.25, 1.5, 2.0…), pour adapter les colonnes."""
    return max(1.0, float(window.tk.call("tk", "scaling")))


def fit(window, width, height):
    """Dimensionne la fenêtre en pixels logiques et réserve les barres du bureau."""
    facteur = max(1, scale(window) * 0.75)
    x = max(320, window.winfo_screenwidth() - 48)
    y = max(240, window.winfo_screenheight() - 104)
    window.minsize(min(480, x), min(300, y))
    window.geometry(
        f"{min(round(width * facteur), x)}x{min(round(height * facteur), y)}"
    )

    # Une fenêtre très basse doit encore donner accès aux dernières actions.
    # Le canevas suit le contenu réel, y compris après un changement d’onglet.
    vue = Canvas(window, highlightthickness=0, borderwidth=0)
    panneau = ttk.Frame(vue)
    cible = vue.create_window(0, 0, window=panneau, anchor="nw")
    horizontal = ttk.Scrollbar(window, orient="horizontal", command=vue.xview)
    vertical = ttk.Scrollbar(window, orient="vertical", command=vue.yview)
    vue.configure(xscrollcommand=horizontal.set, yscrollcommand=vertical.set)
    window.columnconfigure(0, weight=1)
    window.rowconfigure(0, weight=1)
    vue.grid(row=0, column=0, sticky="nsew")
    horizontal.grid(row=1, column=0, sticky="ew")
    vertical.grid(row=0, column=1, sticky="ns")

    def ajuster(event=None):
        """Mesure sans imposer la largeur naturelle des grandes listes."""
        largeur = max(vue.winfo_width(), round(420 * facteur))
        hauteur = max(vue.winfo_height(), panneau.winfo_reqheight())
        vue.itemconfigure(cible, width=largeur, height=hauteur)
        vue.configure(scrollregion=(0, 0, largeur, hauteur))
        for barre, utile in (
            (horizontal, largeur > vue.winfo_width()),
            (vertical, hauteur > vue.winfo_height()),
        ):
            if utile:
                barre.grid()
            else:
                barre.grid_remove()

    def plier(parent):
        """Autorise les titres et les messages à occuper plusieurs lignes."""
        for enfant in parent.winfo_children():
            if enfant.winfo_class() in ("Label", "TLabel"):

                def adapter(event, label=enfant):
                    if event.width > 100:
                        label.configure(wraplength=event.width - 54, justify="left")

                parent.bind("<Configure>", adapter, add="+")
                if parent.winfo_width() > 100:
                    enfant.configure(wraplength=parent.winfo_width() - 54)
            else:
                plier(enfant)

    # Les boutons déplacés sur une nouvelle ligne peuvent augmenter la
    # hauteur demandée sans changer immédiatement la taille du panneau.
    derniere = None

    def mesurer(event):
        nonlocal derniere
        taille = (vue.winfo_width(), vue.winfo_height(), panneau.winfo_reqheight())
        if taille != derniere:
            derniere = taille
            ajuster()

    def suivre_focus(event):
        """Garde la commande sélectionnée au clavier dans la zone visible."""
        champ = event.widget
        if not str(champ).startswith(str(panneau) + "."):
            return
        for position, longueur, origine, espace, total, deplacer in (
            (
                champ.winfo_rootx(),
                champ.winfo_width(),
                vue.winfo_rootx(),
                vue.winfo_width(),
                panneau.winfo_width(),
                vue.xview_moveto,
            ),
            (
                champ.winfo_rooty(),
                champ.winfo_height(),
                vue.winfo_rooty(),
                vue.winfo_height(),
                panneau.winfo_height(),
                vue.yview_moveto,
            ),
        ):
            limite = min(max(position - origine, 0), max(0, espace - longueur))
            if limite != position - origine:
                debut = (
                    panneau.winfo_rootx()
                    if deplacer == vue.xview_moveto
                    else panneau.winfo_rooty()
                )
                deplacer((position - debut - limite) / total)

    window.bind("<Configure>", mesurer, add="+")
    window.bind("<FocusIn>", suivre_focus, add="+")
    window.after_idle(lambda: plier(panneau))
    return panneau


def flow(frame):
    """Redistribue les actions selon la largeur réelle des boutons traduits."""
    items = list(frame.pack_slaves())
    for item in items:
        item.pack_forget()
    previous = [0]

    def arrange(event):
        if event.width < 5 or not items:
            return
        # Une action longue ne doit pas imposer sa largeur aux autres colonnes.
        largeurs = [child.winfo_reqwidth() + 4 for child in items]
        disponible = (
            event.width - 2 * frame.winfo_pixels(frame.cget("padding")[0])
            if frame.cget("padding")
            else event.width
        )
        for cols in range(len(items), 0, -1):
            if sum(max(largeurs[i::cols]) for i in range(cols)) <= disponible:
                break
        if cols == previous[0]:
            return
        for i in range(len(items)):
            frame.columnconfigure(i, weight=int(i < cols))
        previous[0] = cols
        for i, child in enumerate(items):
            child.grid(row=i // cols, column=i % cols, sticky="ew", padx=2, pady=1)

    frame.bind("<Configure>", arrange, add="+")
    for i, child in enumerate(items):
        child.grid(row=0, column=i, padx=2)
