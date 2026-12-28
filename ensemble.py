"""Vue d’ensemble à la demande. Les aperçus X11 restent en mémoire."""
import os
from pathlib import Path
import subprocess
import sys
import unicodedata

from interface import Gdk, GdkPixbuf, Gio, GLib, Gtk, Pango, appliquer, bouton, colonne, defiler, style, texte

import gi
gi.require_version("Wnck", "3.0")
gi.require_version("GdkX11", "3.0")
from gi.repository import GdkX11, Wnck

RACINE = Path(__file__).resolve().parent
RAPIDES = (("Terminal", "terminal", "terminal"), ("Thèmes", "palette", "apparence"),
           ("Périphériques", "peripheriques", "peripheriques"), ("Noyaux", "noyaux", "noyaux"))


CSS = b"""
#ensemble { background-image: radial-gradient(ellipse at 48% -15%, #483269, #1d1833 65%, #110f20); }
#ensemble .recherche { min-height: 38px; padding: 2px 14px; border-radius: 22px;
  font-size: 12pt; background-color: rgba(15,12,30,.63); }
#ensemble .onglet { padding: 2px 15px; border-radius: 17px; }
#ensemble .tuile { padding: 9px; border: 1px solid rgba(200,190,255,.17);
  background: rgba(47,39,73,.79); transition: 140ms ease; border-radius: 16px; }
#ensemble .tuile:hover, #ensemble .tuile:focus { background: rgba(96,75,138,.89); border-color: #bb9cff; }
#ensemble .apercu { background: rgba(14,11,26,.42); border-radius: 10px; }
#ensemble .pastille { background: #4b3b71; border-radius: 9px; padding: 2px 8px; }
#ensemble .nom { font-weight: bold; }
#ensemble .rapide { background: rgba(31,24,51,.77); border-radius: 17px; padding: 5px;
  border: 1px solid rgba(220,200,255,.19); }
#ensemble .rapide button { background: transparent; padding: 6px 12px; border: 0; }
#ensemble .rapide button:hover, #ensemble .rapide button:focus { background: #4a3b6b; }
"""


def normaliser(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.casefold()) if not unicodedata.combining(c))


def miniature(f, largeur, hauteur):
    # Une fenêtre peut disparaître entre son énumération et la lecture X11.
    ecran = Gdk.Screen.get_default()
    if not ecran.is_composited() or f.is_minimized() or not f.is_visible_on_workspace(
            f.get_screen().get_active_workspace()):
        return None
    d = ecran.get_display()
    d.error_trap_push()
    try:
        w = GdkX11.X11Window.foreign_new_for_display(d, f.get_xid())
        if not w or not w.is_viewable():
            return None
        x, y = w.get_width(), w.get_height()
        if x*y > 12000000 or min(x, y) < 1:
            return None
        image = Gdk.pixbuf_get_from_window(w, 0, 0, x, y)
        if image:
            k = min(largeur / image.get_width(), hauteur / image.get_height(), 1)
            return image.scale_simple(max(1, int(image.get_width()*k)), max(1, int(image.get_height()*k)),
                                      GdkPixbuf.InterpType.BILINEAR)
    except (GLib.Error, TypeError):
        return None
    finally:
        d.error_trap_pop_ignored()


def fond_bureau():
    """Utiliser uniquement les paysages de The DE, sans lire les photos personnelles."""
    from apparence import Reglages, BUREAU, PAYSAGES
    dossier = RACINE if os.environ.get("THE_DE_XEPHYR") else Path(GLib.get_user_config_dir())
    nom = "Nocturne"
    try:
        valeurs = Reglages().valeurs[BUREAU]
        choix = {v for k, v in valeurs.items() if k.endswith("/workspace0/last-image")}
        for paysage in PAYSAGES:
            if str(dossier / (paysage + ".svg")) in choix:
                nom = paysage
                break
    except GLib.Error:
        pass
    svg = dossier / (nom + ".svg")
    cache = Path(GLib.get_user_cache_dir()) / "the-de" / (nom + ".png")
    try:
        if not cache.is_file() or cache.stat().st_mtime < svg.stat().st_mtime:
            cache.parent.mkdir(parents=True, exist_ok=True)
            image = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(svg), 960, 600, True)
            image.savev(str(cache), "png", [], [])
        return cache
    except (OSError, GLib.Error):
        return svg


def horodatage():
    return Gtk.get_current_event_time() or GdkX11.x11_get_server_time(Gdk.get_default_root_window())


class Ensemble(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="org.thede.Ensemble")
        self.actif = None
        self.vignettes = {}
        self.apps = None

    def do_activate(self):
        if self.get_windows():
            self.f.close()
            return
        self.ecran = Wnck.Screen.get_default()
        self.ecran.force_update()
        self.f = Gtk.ApplicationWindow(application=self, title="Vue d’ensemble", decorated=False,
                                       skip_taskbar_hint=True, skip_pager_hint=True)
        self.f.set_name("ensemble")
        self.f.set_keep_above(True)
        extra = CSS
        fond = fond_bureau()
        if fond.exists():
            extra += ('#ensemble { background-size: cover; background-image: linear-gradient('
                      'rgba(20,15,37,.61),rgba(17,12,34,.83)),url("' + fond.as_uri() + '"); }').encode()
        appliquer(self.f, extra)
        self.f.connect("key-press-event", self.touche)
        d = self.f.get_display()
        _, x, y = d.get_default_seat().get_pointer().get_position()
        m = d.get_monitor_at_point(x, y).get_geometry()
        self.f.move(m.x, m.y)
        self.f.set_default_size(m.width, m.height)
        self.f.fullscreen()
        self.largeur = min(m.width - 64, 1480)
        self.disponible = m.height
        boite = colonne(spacing=16, margin_top=22, margin_bottom=18)
        boite.set_margin_start((m.width-self.largeur)//2)
        boite.set_margin_end(boite.get_margin_start())
        self.f.add(boite)
        haut = Gtk.Box(spacing=12)
        haut.pack_start(texte("Vue d’ensemble", "titre"), False, False, 0)
        haut.pack_end(bouton("Fermer", self.f.close), False, False, 0)
        haut.pack_end(bouton("Afficher le bureau", self.bureau), False, False, 0)
        boite.add(haut)
        self.entree = style(Gtk.SearchEntry(placeholder_text="Rechercher une fenêtre ou une application…",
                                          halign=Gtk.Align.CENTER, width_chars=44), "recherche")
        self.entree.connect("changed", self.afficher)
        self.entree.connect("activate", lambda *_: self.resultats and self.resultats[0].clicked())
        boite.add(self.entree)
        self.barre = Gtk.Box(spacing=8, halign=Gtk.Align.CENTER)
        boite.add(self.barre)
        self.grille = colonne(spacing=14, margin=4)
        self.scroll = defiler(self.grille)
        boite.pack_start(self.scroll, True, True, 0)
        raccourcis = style(Gtk.Box(halign=Gtk.Align.CENTER, spacing=4), "rapide")
        for nom, icone, module in RAPIDES:
            b = Gtk.Button()
            ligne = Gtk.Box(spacing=8)
            image = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(RACINE / "icones" / (icone+".svg")), 32, 32, True)
            ligne.add(Gtk.Image.new_from_pixbuf(image))
            ligne.add(texte(nom, "nom"))
            b.add(ligne)
            b.connect("clicked", lambda _, m=module: self.ouvrir(m))
            raccourcis.add(b)
        boite.add(raccourcis)
        self.aide = texte("Tape pour chercher   ·   Entrée pour ouvrir   ·   Tab pour parcourir   ·   Échap pour revenir",
                          "secondaire", "petit", xalign=.5)
        boite.add(self.aide)
        self.espaces()
        self.afficher()
        self.f.show_all()
        self.entree.grab_focus()
        self.signaux = [self.ecran.connect(s, self.changement) for s in (
            "window-opened", "window-closed", "workspace-created", "workspace-destroyed")]
        self.f.connect("destroy", self.detacher)

    def detacher(self, *_):
        for signal in self.signaux:
            self.ecran.disconnect(signal)
        self.vignettes.clear()

    def changement(self, ecran, objet):
        if isinstance(objet, Wnck.Window):
            if objet.is_skip_tasklist() and objet.get_xid() not in self.vignettes:
                return
            self.vignettes.pop(objet.get_xid(), None)
        else:
            self.actif = None
            self.espaces()
        self.afficher()

    def espaces(self):
        for widget in self.barre.get_children():
            widget.destroy()
        for espace in [None, *self.ecran.get_workspaces()]:
            titre = "Toutes"
            if espace is not None:
                titre = espace.get_name()
                if not titre.casefold().startswith(("bureau", "workspace")):
                    titre = "Bureau " + titre
            b = style(Gtk.ToggleButton(label=titre), "onglet")
            b.set_active(espace == self.actif)
            b.connect("clicked", self.filtrer, espace)
            self.barre.add(b)
        self.barre.show_all()

    def filtrer(self, bouton, espace):
        self.actif = espace
        self.espaces()
        self.afficher()
        self.entree.grab_focus()

    def bureau(self):
        self.f.hide()
        self.ecran.toggle_showing_desktop(True)
        self.f.close()

    def rejoindre(self, espace, f=None):
        heure = horodatage()
        self.f.hide()
        if espace and espace != self.ecran.get_active_workspace():
            espace.activate(heure)
        if f:
            f.activate(heure)
        Gdk.Display.get_default().sync()
        self.f.close()

    def ouvrir(self, module):
        subprocess.Popen(["/usr/bin/python3", str(RACINE / (module + ".py"))], cwd=Path.home())
        self.f.close()

    def lancer(self, app):
        try:
            app.launch([], self.f.get_display().get_app_launch_context())
        except GLib.Error as erreur:
            self.aide.set_text(erreur.message)
            return
        self.f.close()

    def carte(self, f, largeur):
        b = style(Gtk.Button(), "tuile")
        contenu = colonne(spacing=9)
        b.add(contenu)
        xid = f.get_xid()
        dimension = (largeur, self.hauteur)
        if xid not in self.vignettes or self.vignettes[xid][0] != dimension:
            self.vignettes[xid] = (dimension, miniature(f, largeur, self.hauteur))
        boite = style(Gtk.Box(halign=Gtk.Align.FILL), "apercu")
        boite.set_size_request(-1, self.hauteur)
        image = self.vignettes[xid][1] or f.get_icon()
        boite.pack_start(Gtk.Image.new_from_pixbuf(image), True, True, 0)
        contenu.add(boite)
        ligne = Gtk.Box(spacing=8)
        ligne.add(Gtk.Image.new_from_pixbuf(f.get_mini_icon()))
        label = texte(f.get_name(), "nom", ellipsize=Pango.EllipsizeMode.END, max_width_chars=18)
        ligne.pack_start(label, True, True, 0)
        espace = f.get_workspace()
        if espace:
            ligne.pack_end(texte(espace.get_name(), "pastille", "petit"), False, False, 0)
        contenu.add(ligne)
        b.set_tooltip_text(f.get_name())
        b.connect("clicked", lambda *_: self.rejoindre(espace, f))
        return b

    def afficher(self, *_):
        for w in self.grille.get_children():
            w.destroy()
        self.resultats = []
        filtre = normaliser(self.entree.get_text().strip())
        ouvertes = [f for f in reversed(self.ecran.get_windows_stacked())
                    if not f.is_skip_tasklist() and f.get_window_type() in
                    (Wnck.WindowType.NORMAL, Wnck.WindowType.DIALOG)
                    and (not self.actif or f.is_on_workspace(self.actif))
                    and filtre in normaliser((f.get_name() or "")+" "+(f.get_class_group_name() or ""))]
        ligne = Gtk.Box(spacing=12)
        ligne.add(texte(f"Fenêtres ouvertes  ·  {len(ouvertes)}", "section"))
        if self.actif:
            ligne.pack_end(bouton("Rejoindre ce bureau", lambda: self.rejoindre(self.actif)), False, False, 0)
        self.grille.add(ligne)
        n = max(2, min(4, self.largeur // 322))
        n = min(n, max(2, len(ouvertes))) if ouvertes else n
        lignes = 2 if len(ouvertes) > n or filtre else 1
        self.hauteur = min(400, max(92, (self.disponible - 325) // lignes - 68))
        largeur = (self.largeur-24)//n-42
        if len(ouvertes) == 1:
            largeur = min(700, self.largeur-36)
        grille = Gtk.Grid(column_homogeneous=True, column_spacing=14, row_spacing=14)
        self.grille.add(grille)
        for i, f in enumerate(ouvertes):
            carte = self.carte(f, largeur)
            if len(ouvertes) == 1:
                carte.set_halign(Gtk.Align.CENTER)
                carte.set_size_request(largeur+22, -1)
            self.resultats.append(carte)
            grille.attach(carte, i % n, i // n, 1, 1)
        if not ouvertes:
            self.grille.add(texte("Aucune fenêtre ne correspond." if filtre else "Ce bureau est libre.",
                                    "secondaire", xalign=.5, margin=6))
        if filtre or not ouvertes:
            if self.apps is None:
                self.apps = sorted((a for a in Gio.AppInfo.get_all() if a.should_show()),
                                   key=lambda a: a.get_display_name().casefold())
            apps = [a for a in self.apps if filtre in normaliser(a.get_display_name())]
            apps.sort(key=lambda a: not normaliser(a.get_display_name()).startswith(filtre))
            self.grille.add(texte("Applications", "section"))
            grille = Gtk.Grid(column_homogeneous=True, column_spacing=12, row_spacing=10)
            self.grille.add(grille)
            for i, app in enumerate(apps):
                tuile = style(Gtk.Button(), "tuile")
                ligne = Gtk.Box(spacing=12)
                if app.get_icon():
                    ligne.add(Gtk.Image.new_from_gicon(app.get_icon(), Gtk.IconSize.LARGE_TOOLBAR))
                ligne.add(texte(app.get_display_name(), ellipsize=Pango.EllipsizeMode.END, max_width_chars=24))
                tuile.add(ligne)
                tuile.connect("clicked", lambda _, a=app: self.lancer(a))
                self.resultats.append(tuile)
                grille.attach(tuile, i%n, i//n, 1, 1)
            if not apps:
                self.grille.add(texte("Aucune application trouvée.", "secondaire", xalign=.5))
        self.grille.show_all()
        self.scroll.get_vadjustment().set_value(0)

    def touche(self, f, evenement):
        if evenement.keyval == Gdk.KEY_Escape:
            self.f.close()
            return True
        if evenement.keyval == Gdk.KEY_Down and self.entree.is_focus() and self.resultats:
            self.resultats[0].grab_focus()
            return True
        return False


if __name__ == "__main__":
    if sys.argv[1:] == ["--bureau"]:
        ecran = Wnck.Screen.get_default()
        ecran.force_update()
        ecran.toggle_showing_desktop(not ecran.get_showing_desktop())
        Gdk.Display.get_default().sync()
    else:
        raise SystemExit(Ensemble().run())
