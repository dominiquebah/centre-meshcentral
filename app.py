"""Interface GTK du Centre de contrôle pour Linux.

Une fenêtre conserve son profil de connexion pour toute sa durée de vie.
Trois états sont séparés : le dernier relevé du serveur (data), les valeurs
d’origine (values) et les seules différences à valider (pending). Un aperçu
de sauvegarde passe par le même circuit que la saisie manuelle. Seul review
peut déclencher l’écriture. Les appels réseau ne manipulent aucun widget.
"""

from languages import tr
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk as G, Gdk, GLib, Gio, Pango
from fields import fields, choices, json, extension_tips
import subprocess, threading, re, os

import client, sys, updates, languages

base = client.base
selected = os.getenv("CENTRE_MESH_PROFILE", next(iter(client.profiles()), "Principal"))
demo = os.getenv("CENTRE_MESH_DEMO") == "1" or selected not in client.profiles()
try:
    config = {"host": "mesh.example.org"} if demo else client.load(selected)
except (ValueError, KeyError, OSError):
    demo = True
    config = {"host": "mesh.example.org"}
url = client.address(config)


def request(**args):
    """Interroge le profil choisi ou fournit les valeurs fictives."""
    return client.request(None if demo else config, **args)


def manager():
    """Ouvre le gestionnaire de profils dans un processus distinct."""
    subprocess.Popen([sys.executable, str(base / "portable.py"), "--profiles"])


def button(name, fn, style=None):
    """Associe un bouton GTK à une action sans argument."""
    b = G.Button(label=name)
    b.connect("clicked", lambda *_: fn())
    if style:
        b.get_style_context().add_class(style)
    return b


def label(t, style="body"):
    """Construit un libellé multiligne avec la classe visuelle demandée."""
    w = G.Label(label=t, xalign=0, wrap=True)
    w.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
    w.get_style_context().add_class(style)
    return w


def box(vertical=False, space=8, style=None):
    """Construit un conteneur horizontal ou vertical."""
    w = G.Box(orientation=int(vertical), spacing=space)
    if style:
        w.get_style_context().add_class(style)
    return w


def showval(v):
    """Présente les valeurs brutes dans le récapitulatif."""
    if v is None:
        return tr("Par défaut")
    if isinstance(v, bool):
        return tr("Oui") if v else tr("Non")
    return str(v)


def masked(k, v):
    """Présente une valeur sans jamais révéler un secret."""
    if v is not None and fields[k][2].get("secret"):
        return "••••"
    return showval(v)


tips = {
    tr("Présence et accord"): tr(
        "Ces règles ajoutent des protections pour tout le domaine. Les groupes et les utilisateurs peuvent aussi imposer leurs propres règles."
    ),
    tr("Accords automatiques"): tr(
        "Une règle active peut accorder un accès sans réponse. Vérifiez aussi les règles générales. Vous pouvez retirer ces exceptions ici."
    ),
    tr("Demandes d’accord"): tr(
        "Ces textes apparaissent quand une règle exige un accord. {0} indique le nom réel du technicien et {1} son identifiant."
    ),
    "Notifications": tr(
        "Ces textes sont utilisés lorsque la notification correspondante est active. {0} indique le nom réel et {1} l’identifiant."
    ),
    tr("Identification"): tr(
        "La fiche meshagent.tag peut alimenter l’inventaire. Les informations de l’installateur concernent les prochaines installations. Le nom du service et le dossier existants sont protégés."
    ),
    tr("Connexion"): tr(
        "Choisissez Ping pour attendre une réponse ou Pong pour maintenir le lien. La compression des agents dépend aussi de celle du serveur."
    ),
    tr("Inscriptions"): tr(
        "Définissez ensemble la durée et le nombre. Plusieurs postes derrière la même box partagent une adresse IP. Un blocage peut tous les affecter."
    ),
    "Sessions": tr(
        "Ces choix concernent le domaine sélectionné. Les permissions individuelles restent dans la console web."
    ),
    tr("Mises à jour"): tr(
        "Le moteur natif est le choix standard. Suspendre les mises à jour retarde aussi les correctifs de sécurité."
    ),
    tr("Mobile et assistant"): tr(
        "Les images PNG doivent déjà se trouver dans le dossier de données du serveur. La prise en charge dépend de la plateforme."
    ),
}


tips.update(extension_tips)


class Window(G.ApplicationWindow):
    """Vue GTK d’un profil avec prévisualisation, validation et historique."""

    def __init__(self, app):
        """Construit la navigation et les contrôles selon les extensions actives."""
        super().__init__(application=app, title=tr("Centre de contrôle MeshCentral"))
        display = Gdk.Display.get_default()
        monitor = display.get_primary_monitor() or display.get_monitor(0)
        area = monitor.get_workarea()
        # GDK renvoie la surface utile en pixels logiques, déjà corrigée
        # du facteur entier du moniteur. On adapte aussi les grandes polices.
        self.unit = max(1, self.create_pango_layout("Ag").get_pixel_size()[1] / 18)
        self.set_default_size(
            min(round(1100 * self.unit), area.width - 40),
            min(round(735 * self.unit), area.height - 86),
        )
        self.set_icon_from_file(str(base / "icon.svg"))
        css = G.CssProvider()
        css.load_from_data(b"""
        window {background:#f2f5fa;color:#193552} headerbar label {color:white} headerbar {background:#102541} dialog label {color:#193552} dialog button label {color:white} .side {background:#102541;padding:20px 14px}
        .side label {color:#dae6fa} .side button {background:none;border:none;box-shadow:none;padding:7px 10px;text-shadow:none}
        .side button:hover,.side .active {background:#245080;border-radius:8px}
        .side .brand {color:#58ead3;font-weight:bold;font-size:1.19em}
        .title {color:#102541;font-size:1.5em;font-weight:bold}
        .body {color:#193552;font-weight:600} .note {color:#536982;font-size:0.75em}
        .side .active label {color:#80f4df;font-weight:bold}
        .card.changed {background:#e2f7f1;border:1px solid #00776b}
        .card {background:white;border:1px solid #dfe7ef;border-radius:10px;padding:13px}
        .primary {background:#006c63;border:0;text-shadow:none;box-shadow:none;padding:10px 18px}
        .primary label {color:white} .primary:disabled {background:#708599}
        entry,combobox button {background:#f7faff;color:#102541;border:1px solid #ccd9e7;border-radius:6px;min-height:32px}
        entry {caret-color:#102541} combobox button label {color:#102541}
        /* Les menus GTK sont des fenetres separees. Fixer ensemble le fond
           et le texte evite un texte sombre sur le fond du theme systeme. */
        menu, .menu {background:#ffffff;color:#102541;border:1px solid #b5c6db}
        menuitem, menuitem cellview, menuitem label, dialog menuitem label {
            background:transparent;color:#102541;text-shadow:none;
        }
        menuitem {padding:7px 10px}
        menuitem:hover, menuitem:focus, menuitem:active {
            background:#075f59;color:#ffffff;border-radius:5px;
        }
        menuitem:hover *, menuitem:focus *, menuitem:active * {
            color:#ffffff;background:transparent;text-shadow:none;
        }
        menuitem:disabled,menuitem:disabled * {color:#586c82}
        combobox button arrow {color:#102541}
        combobox button:focus, combobox button:checked {border-color:#00776b}
        dialog button:not(.primary) {background:#203e61;text-shadow:none}
        dialog button:not(.primary):hover {background:#245080}
        """)
        G.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css, 600)
        root = box()
        self.add(root)
        # La navigation complète défile, y compris les raccourcis du bas.
        self.sidebar = G.ScrolledWindow()
        self.sidebar.set_policy(G.PolicyType.NEVER, G.PolicyType.AUTOMATIC)
        root.add(self.sidebar)
        side = box(True, 4, "side")
        self.sidebar.add(side)
        close_menu = button("◈  MeshCentral    ‹", self.toggle_menu)
        close_menu.get_child().get_style_context().add_class("brand")
        side.add(close_menu)
        side.add(label(tr("CENTRE DE CONTRÔLE\n"), "note"))
        self.language_button = button(
            "FR   /   EN    ·    " + languages.SWITCH, self.switch_language
        )
        side.add(self.language_button)
        navigation = box(True, 3)
        side.pack_start(navigation, True, True, 0)
        self.nav = {}
        for g, _, _ in fields.values():
            if g in self.nav:
                continue
            b = button(f"{len(self.nav) + 1:02}    {g}", lambda g=g: self.navigate(g))
            b.get_child().set_xalign(0)
            navigation.add(b)
            self.nav[g] = b
        upgrade = button(
            tr("Mises à jour"),
            lambda: subprocess.Popen([sys.executable, str(base / "update_window.py")]),
        )
        side.add(
            button(
                tr("Catalogue et extensions"),
                lambda: subprocess.Popen([sys.executable, str(base / "explorer.py")]),
            )
        )
        side.add(upgrade)
        side.add(
            button(
                tr("Aide et contact"),
                lambda: subprocess.Popen([sys.executable, str(base / "assistance.py")]),
            )
        )
        if not demo and app is not None:

            def check_release():
                """Signale une nouvelle publication dans la barre latérale."""
                if updates.notice():
                    GLib.idle_add(upgrade.set_label, tr("●  Mise à jour disponible"))

            threading.Thread(target=check_release, daemon=True).start()
        side.pack_end(
            button(
                tr("Postes et groupes  ↗"),
                lambda: (
                    self.dialog(
                        tr("Démonstration"),
                        tr(
                            "Cliquez sur Serveurs puis Nouveau pour configurer votre première connexion."
                        ),
                    )
                    if demo
                    else Gio.AppInfo.launch_default_for_uri(url, None)
                ),
            ),
            False,
            False,
            0,
        )
        main = box(True, 13)
        main.set_margin_end(22)
        main.set_margin_start(14)
        main.set_margin_top(20)
        main.set_margin_bottom(16)
        root.pack_start(main, True, True, 0)
        top = box()
        self.content = main
        self.compact = None
        self.stack = None
        self.top = top
        main.add(top)
        controls = box()
        top.pack_end(controls, False, False, 0)
        self.menu_button = button("☰  Menu", self.toggle_menu)
        controls.add(self.menu_button)
        self.state = label(tr("Connexion au serveur…"))
        self.state.set_size_request(118, -1)
        top.pack_start(self.state, True, True, 0)
        self.back = button(tr("Historique"), self.history)
        controls.add(self.back)
        controls.add(button(tr("Serveurs"), manager))
        self.reload = button(tr("Actualiser"), self.refresh)
        controls.add(self.reload)
        self.search = G.SearchEntry(
            placeholder_text=tr("Rechercher un réglage dans toutes les rubriques…")
        )
        main.add(self.search)
        self.search.connect("changed", lambda *_: self.filter())
        self.connect("key-press-event", self.shortcut)
        self.title = label("", "title")

        self.tip = label("", "note")
        self.tip.set_max_width_chars(90)

        self.scroll = G.ScrolledWindow()
        self.scroll.set_policy(G.PolicyType.AUTOMATIC, G.PolicyType.AUTOMATIC)
        main.pack_start(self.scroll, True, True, 0)
        rows = box(True, 8)
        self.scroll.add(rows)
        rows.add(self.title)
        rows.add(self.tip)
        self.widgets = {}
        self.sub_base = {}
        self.cards = {}
        self.values = {}
        self.typed = {}
        self.type_choice = {}
        self.pending = {}
        self.busy = False
        self.data = {}
        for k, (g, l, m) in fields.items():
            r = box(False, 10, "card")
            rows.add(r)
            self.cards[k] = r
            left = box(True, 4)
            r.pack_start(left, True, True, 0)
            a = label(l)
            a.set_max_width_chars(40)
            left.add(a)
            sub = label(k[2:], "note")
            sub.set_line_wrap(False)
            sub.set_max_width_chars(40)
            sub.set_ellipsize(Pango.EllipsizeMode.END)
            left.add(sub)
            r.set_tooltip_text(l + " · " + k[2:])
            name = k.split(".")[-1]
            opts = choices.get(name)
            if m["type"] == "boolean":
                opts = {True: tr("Oui"), False: tr("Non")}
            if opts:
                w = G.ComboBoxText()
                w.append("null", tr("Par défaut"))
                for val, t in opts.items():
                    w.append(json.dumps(val), t)
            else:
                w = G.Entry(width_chars=26, placeholder_text=tr("Par défaut"))
                if name in ["companyName", "serviceName"]:
                    w.set_editable(False)
                    w.set_tooltip_text(tr("Lecture seule · chemin ou service existant"))
                elif m.get("secret"):
                    w.set_visibility(False)
            if m.get("union") and not m.get("secret"):
                kind_box = G.ComboBoxText()
                for kind in (m.get("union_kinds") or []):
                    kind_box.append(kind, client.type_label(kind))
                self.type_choice[k] = kind_box
                kind_box.connect("changed", lambda w, k=k: self.change(k))
                holder = box(True, 4)
                holder.pack_start(kind_box, False, False, 0)
                holder.pack_start(w, True, True, 0)
                r.add(holder)
            else:
                r.add(w)
            self.widgets[k] = (w, sub)
            try:
                w.get_accessible().set_name(l)
                w.get_accessible().set_description(g + " · " + k[2:])
            except Exception:
                pass
            w.connect("changed", lambda w, k=k: self.change(k))
        bottom = box()
        self.bottom = bottom
        main.add(bottom)
        self.count = label("", "note")
        self.count.set_size_request(118, -1)
        bottom.pack_start(self.count, True, True, 0)
        self.cancel = button(tr("Annuler"), lambda: self.fill(self.values))
        actions = box()
        bottom.pack_end(actions, False, False, 0)
        actions.add(self.cancel)
        self.apply = button(tr("Vérifier et appliquer"), self.review, "primary")
        actions.add(self.apply)
        self.connect("delete-event", self.closing)
        self.geometry_idle = None
        self.connect("size-allocate", self.layout)
        self.adapt(*self.get_default_size())
        self.show_all()
        self.resize(*self.get_default_size())
        self.navigate(next(iter(self.nav)))
        self.fetch()

    def toggle_menu(self):
        """Sur petit écran, le menu prend la place du formulaire sans perdre la saisie."""
        visible = not self.sidebar.get_visible()
        self.sidebar.set_visible(visible)
        self.menu_button.set_visible(not visible)
        self.content.set_visible(not (visible and self.compact))

    def layout(self, widget, allocation):
        """Diffère les changements de disposition pour finir le dessin en cours."""
        self.next_dimensions = (allocation.width, allocation.height)
        if self.geometry_idle is None:
            self.geometry_idle = GLib.idle_add(self.finish_layout)

    def finish_layout(self):
        """Regroupe les redimensionnements successifs en un seul recalcul."""
        self.geometry_idle = None
        if self.get_realized():
            self.adapt(*self.next_dimensions)
        return False

    def adapt(self, width, height):
        """Réorganise les mêmes contrôles sans perdre valeurs, focus ou brouillon."""
        compact = width < 1000 * self.unit or height < 540 * self.unit
        if compact != self.compact:
            self.compact = compact
            self.sidebar.set_hexpand(compact)
            self.sidebar.set_visible(not compact)
            self.menu_button.set_visible(compact)
            self.content.show()
        stack = width < 880 * self.unit
        if self.stack != stack:
            self.stack = stack
            direction = G.Orientation.VERTICAL if stack else G.Orientation.HORIZONTAL
            for card in self.cards.values():
                card.set_orientation(direction)
            self.top.set_orientation(direction)
            self.bottom.set_orientation(direction)
            self.top.set_spacing(3 if stack else 8)
            self.bottom.set_spacing(3 if stack else 8)
        short = height < 620 * self.unit
        self.content.set_spacing(5 if short else 13)
        self.content.set_margin_top(5 if short else 20)
        self.content.set_margin_bottom(5 if short else 16)

    def switch_language(self):
        """Relance cette fenêtre dans l’autre langue sans perdre un brouillon."""
        if self.busy:
            return
        if self.pending:
            self.dialog(
                tr("Changement de langue"),
                tr("Terminez ou annulez vos modifications avant de changer de langue."),
            )
            return
        try:
            languages.save(languages.OTHER)
            subprocess.Popen(
                [sys.executable, str(base / "app.py")],
                env={**os.environ, "CENTRE_MESH_LANG": languages.OTHER},
            )
        except OSError as exc:
            return self.dialog(tr("Erreur"), str(exc))
        application = self.get_application()
        self.destroy()
        if application is not None:
            application.quit()

    def shortcut(self, window, event):
        """Ctrl+F cible la recherche, Échap rétablit la rubrique en cours."""
        if event.state & Gdk.ModifierType.CONTROL_MASK and event.keyval in (
            Gdk.KEY_f,
            Gdk.KEY_F,
        ):
            if self.compact and self.sidebar.get_visible():
                self.toggle_menu()
            self.search.grab_focus()
            self.search.select_region(0, -1)
            return True
        if (
            event.keyval == Gdk.KEY_Escape
            and self.compact
            and self.sidebar.get_visible()
        ):
            self.toggle_menu()
            return True
        if event.keyval == Gdk.KEY_Escape and self.search.get_text():
            self.search.set_text("")
            return True
        return False

    def navigate(self, g):
        """Ouvre une rubrique et efface la recherche."""
        if self.compact:
            self.sidebar.hide()
            self.menu_button.show()
            self.content.show()
        self.group = g
        self.search.set_text("")
        self.filter()

    # Une recherche couvre toutes les rubriques, sans effacer les modifications.
    def filter(self):
        """Filtre les cartes par rubrique, texte et compatibilité du serveur."""
        q = self.search.get_text().strip().casefold()
        n = 0
        for k, r in self.cards.items():
            g, l, _ = fields[k]
            vis = client.matches(q, k, l, g) if q else g == self.group
            vis = vis and k in self.data.get("available", fields)
            r.set_visible(vis)
            n += vis
        for g, b in self.nav.items():
            c = b.get_style_context()
            (c.add_class if g == self.group and not q else c.remove_class)("active")
        self.title.set_text(
            ((str(n) + tr(" résultats")) if n != 1 else tr("1 résultat"))
            if q
            else self.group
        )
        self.tip.set_text(
            tr("Recherche dans les réglages du serveur et du domaine.")
            if q
            else tips.get(self.group, "")
        )
        if n == 0:
            self.tip.set_text(
                tr(
                    "Aucun réglage disponible. Essayez un autre mot ou consultez Catalogue et extensions."
                )
            )
        self.scroll.get_vadjustment().set_value(0)

    def dialog(self, t, msg, action=None):
        """Renvoie vrai uniquement après confirmation explicite."""
        d = G.MessageDialog(
            transient_for=self,
            modal=True,
            text=t,
            message_type=G.MessageType.QUESTION if action else G.MessageType.INFO,
        )
        d.add_button(tr("Annuler") if action else tr("Fermer"), G.ResponseType.CANCEL)
        if action:
            d.add_button(action, G.ResponseType.OK)
        s = G.ScrolledWindow(
            min_content_width=max(220, min(510, self.get_size()[0] - 90)),
            min_content_height=min(
                max(65, self.get_size()[1] - 230), 350, 85 + 30 * msg.count("\n")
            ),
        )
        a = G.Label(
            label=msg,
            wrap=True,
            xalign=0,
            yalign=0,
            max_width_chars=65,
            selectable=True,
        )
        a.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
        s.add(a)
        d.get_content_area().add(s)
        d.show_all()
        ok = d.run() == G.ResponseType.OK
        d.destroy()
        return ok

    def closing(self, *_):
        """Bloque la fermeture pendant les échanges et protège les changements locaux."""
        return self.busy or (
            bool(self.pending)
            and not self.dialog(
                tr("Quitter sans enregistrer ?"),
                tr("Les changements en attente seront perdus."),
                tr("Quitter"),
            )
        )

    def refresh(self):
        """Recharge le serveur après vérification des changements en attente."""
        if not self.busy and (
            not self.pending
            or self.dialog(
                tr("Recharger la configuration ?"),
                tr("Les modifications en attente seront perdues."),
                tr("Recharger"),
            )
        ):
            self.fetch()

    # Exécute le transport hors du fil graphique. Seul GTK actualise les widgets.
    def fetch(self, **args):
        """Exécute le transport dans un fil de travail."""
        self.busy = True
        self.update()
        self.state.set_text(
            tr("Sauvegarde et redémarrage…")
            if "changes" in args
            else tr("Lecture du serveur…")
        )

        def run():
            """Transmet le résultat du fil de travail à la boucle GTK."""
            try:
                d = request(**args)
            except Exception:
                d = {
                    "error": tr(
                        "Connexion SSH ou lecture impossible. Vérifiez le réseau et actualisez avant toute nouvelle opération."
                    )
                }
            GLib.idle_add(self.receive, d, args)

        threading.Thread(target=run, daemon=True).start()

    # Recharge les valeurs relues sur le serveur et traite les erreurs de connexion.
    def receive(self, d, args):
        """Affiche le relevé serveur ou signale une erreur de connexion."""
        self.busy = False
        if "error" in d:
            self.data = {}
            self.state.set_text(tr("État du serveur à vérifier"))
            self.update()
            self.dialog(tr("Opération interrompue"), d["error"])
            return
        self.data = d
        self.filter()
        self.values = d["values"]
        self.state.set_text(
            (
                tr("◉  Démonstration")
                if demo
                else tr("●  En ligne")
                if d["ok"]
                else tr("Service indisponible")
            )
            + f"   ·   {config['host']}   ·   "
            + d["version"]
            + (tr(" · Lecture seule") if not d.get("known", True) else "")
        )
        self.fill(d["preview"] if d["preview"] is not None else self.values)
        if d.get("ignored"):
            self.dialog(
                tr("Paramètres ignorés"),
                tr(
                    "Certains paramètres de la sauvegarde sont incompatibles avec la configuration actuelle et ont été ignorés."
                ),
            )
        if "changes" in args:
            self.dialog(
                tr("Service redémarré et vérifié"),
                tr(
                    "Configuration relue sur le serveur. Les agents peuvent mettre quelques instants à se reconnecter."
                ),
            )
        if d.get("new_port") is not None:
            self.dialog(
                tr("Port modifié"),
                tr("Le port du serveur est désormais ")
                + str(d["new_port"])
                + tr(". Mettez à jour le profil avant la prochaine connexion."),
            )

    # Remplit les champs sans déclencher de modifications parasites.
    def fill(self, values):
        """Remplit les contrôles sans déclencher de changements parasites."""
        self.loading = True
        self.pending = {}
        for k, (w, sub) in self.widgets.items():
            if k not in self.data.get("available", fields):
                continue
            v = values.get(k)
            old = self.values.get(k)
            m = fields[k][2]
            if k.endswith(("companyName", "serviceName")):
                v = old
            if isinstance(w, G.ComboBoxText):
                w.set_sensitive(True)
                w.set_active_id(json.dumps(v))
                if w.get_active_id() != json.dumps(v):
                    w.set_active_id("null")
                    w.set_sensitive(False)
                    w.set_tooltip_text(tr("Valeur non modifiable dans cette vue."))
            else:
                self.typed[k] = v
                if m.get("union"):
                    kind_box = self.type_choice.get(k)
                    if kind_box is not None:
                        kind_box.set_active_id(client.kind_of(v))
                w.set_text("" if v is None or m.get("secret") else (json.dumps(v) if isinstance(v, (list, dict, bool)) else str(v)))
            sub.set_text(
                (tr("Serveur") if k.startswith("s.") else tr("Domaine"))
                + " · "
                + k[2:]
                + (
                    " · " + showval(fields[k][2]["default"])
                    if old is None and fields[k][2].get("default") is not None
                    else ""
                )
            )
            self.sub_base[k] = sub.get_text()
        self.loading = False
        for k in fields:
            self.change(k)
        self.update()

    # Compare la valeur typée au dernier relevé. Une valeur vide rétablit le défaut.
    def change(self, k):
        """Convertit le champ modifié et recalcule son écart à la valeur lue."""
        if getattr(self, "loading", True):
            return
        if k not in self.data.get("available", fields):
            return
        w, sub = self.widgets[k]
        if not w.get_sensitive():
            return
        m = fields[k][2]
        old = self.values.get(k)
        if isinstance(w, G.ComboBoxText):
            v = json.loads(w.get_active_id()) if w.get_active_id() else old
        else:
            v = w.get_text() or None
            if m.get("secret") and v is None:
                self.cards[k].get_style_context().remove_class("changed")
                self.pending.pop(k, None)
                self.update()
                return
            if v and m["type"] == "integer" and re.fullmatch("[0-9]{1,10}", v):
                v = int(v)
            elif v and m["type"] == "number":
                try:
                    v = float(v)
                except ValueError:
                    pass
            elif m["type"] == "boolean" and v is not None:
                low = str(v).strip().lower()
                if low in ("true", "1", "yes", "on"):
                    v = True
                elif low in ("false", "0", "no", "off"):
                    v = False
            if m.get("union") and isinstance(v, str):
                kind_box = self.type_choice.get(k)
                kind = kind_box.get_active_id() if kind_box is not None else None
                v = client.coerce_union(v, kind)
        # Une valeur vide déjà présente ne doit pas produire une suppression
        # simplement parce qu’un formulaire vient d’être ouvert.
        card = self.cards[k].get_style_context()
        if client.same(v, old):
            card.remove_class("changed")
            self.pending.pop(k, None)
            self.widgets[k][1].set_text(self.sub_base.get(k, ""))
        else:
            card.add_class("changed")
            self.pending[k] = v
            self.widgets[k][1].set_text(
                self.sub_base.get(k, "")
                + "  •  "
                + tr("modifié")
                + (
                    ("  ·  " + client.type_label(client.kind_of(v)))
                    if m.get("union")
                    else ""
                )
            )
        self.update()

    # Désactive les actions incompatibles avec une opération en cours.
    def update(self):
        """Synchronise les boutons avec la disponibilité du serveur."""
        n = len(self.pending)
        ready = (
            not self.busy
            and self.data.get("ok", False)
            and self.data.get("known", True)
        )
        self.scroll.set_sensitive(ready)
        self.apply.set_label(
            tr("Voir les changements") if demo else tr("Vérifier et appliquer")
        )
        self.apply.set_sensitive(ready and n > 0)
        self.cancel.set_sensitive(not self.busy and n > 0)
        self.reload.set_sensitive(not self.busy)
        self.language_button.set_sensitive(not self.busy)
        self.back.set_sensitive(ready and not n)
        self.count.set_text(
            (str(n) + tr(" modification(s) en attente"))
            if n
            else (
                str(len(self.data.get("available", fields)))
                + tr(" réglages  ·  ")
                + str(config.get("domain") or tr("Domaine principal"))
            )
        )

    # Charge une ancienne sélection en aperçu. Aucune écriture à ce stade.
    def history(self):
        """Propose les copies disponibles pour une prévisualisation."""
        if not self.data["history"]:
            return self.dialog(
                tr("Aucune sauvegarde"),
                tr(
                    "Une copie privée sera créée sur le serveur avant chaque modification."
                ),
            )
        d = G.Dialog(title=tr("Sauvegardes du serveur"), transient_for=self, modal=True)
        d.add_button(tr("Fermer"), 0)
        d.add_button(tr("Prévisualiser"), 1)
        c = G.ComboBoxText()
        for x in self.data["history"]:
            c.append(x, x)
        for x in self.data.get("legacy", []):
            c.append(x, tr("Copie ancienne d'origine inconnue · ") + x)
        c.set_active(0)
        hint = label(
            tr("Recharger les réglages modifiables uniquement · heure du serveur")
        )
        hint.set_max_width_chars(32)
        d.get_content_area().add(hint)
        d.get_content_area().add(c)
        d.show_all()
        ok = d.run()
        x = c.get_active_id()
        d.destroy()
        if ok == 1:
            self.fetch(preview=x)

    # Contrôle la cohérence puis demande confirmation avant le redémarrage.
    def review(self):
        """Valide et présente le détail des modifications avant envoi."""
        try:
            client.check(self.values, self.pending)
        except ValueError as exc:
            return self.dialog(tr("Réglage à vérifier"), str(exc))
        if demo:
            lines = [
                fields[k][1] + " · " + masked(k, self.values.get(k)) + " → " + masked(k, v)
                for k, v in self.pending.items()
            ]
            return self.dialog(
                tr("Simulation locale"),
                "\n".join(lines) + tr("\n\nAucune modification ne sera envoyée."),
            )
        msg = selected + " · " + client.target_summary(config, self.data, self.pending)
        msg += tr(
            "La sauvegarde puis le redémarrage interrompront les sessions en cours.\n"
        )
        for k, v in self.pending.items():
            msg += f"\n{fields[k][0]} · {fields[k][1]}\n{masked(k, self.values.get(k))} → {masked(k, v)}\n"
        if self.dialog(
            tr("Appliquer sur le serveur de production ?"),
            msg,
            tr("Sauvegarder et appliquer"),
        ):
            self.fetch(changes=self.pending.copy(), hash=self.data["hash"])


def start(app):
    """Affiche la fenêtre principale de cette instance."""
    (app.get_active_window() or Window(app)).present()


if __name__ == "__main__":
    GLib.set_prgname("fr.dominiquebah.CentreMesh")
    app = G.Application(
        application_id="fr.dominiquebah.CentreMesh",
        flags=Gio.ApplicationFlags.NON_UNIQUE,
    )
    app.connect("activate", start)
    app.run()
