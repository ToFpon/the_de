"""Fenêtre de suivi du matériel de The DE, à la demande."""
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk, Pango

from sondes import SONDES, Sonde


CSS = b"""
#suivi { background: #171425; color: #f7f4ff; }
#suivi headerbar { background: #302748; color: #f7f4ff; border: 0; box-shadow: none; }
#suivi headerbar button { color: #f7f4ff; background: transparent; text-shadow: none;
  border: none; box-shadow: none; -gtk-icon-shadow: none; }
#suivi headerbar button:hover { background: #51416f; }
#suivi headerbar .subtitle { color: #d9c9f1; }
#suivi .carte { background: #252036; border-radius: 15px; border: 1px solid #3c3453; }
#suivi .nom { font-size: 10pt; font-weight: bold; color: #d3baff; }
#suivi .titre { font-size: 14pt; font-weight: bold; }
#suivi .detail { color: #c1bbd3; font-size: 10pt; }
#suivi .actif { color: #75e3c2; }
#suivi .attente { color: #ffc184; }
#suivi .repos { color: #b7adce; }
"""


def style(objet, classe):
    objet.get_style_context().add_class(classe)
    return objet


class Carte(Gtk.Box):
    def __init__(self, nom, icone):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        style(self, "carte")
        contenu = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, margin=14)
        self.add(contenu)
        ligne = Gtk.Box(spacing=8, margin_bottom=3)
        ligne.pack_start(style(Gtk.Image.new_from_icon_name(icone, Gtk.IconSize.MENU), "nom"),
                         False, False, 0)
        ligne.add(style(Gtk.Label(label=nom), "nom"))
        self.point = Gtk.Label(label="●")
        ligne.pack_end(self.point, False, False, 0)
        contenu.add(ligne)
        self.titre = style(Gtk.Label(label="Lecture…", xalign=0), "titre")
        self.detail = style(Gtk.Label(xalign=0), "detail")
        for texte in (self.titre, self.detail):
            texte.set_ellipsize(Pango.EllipsizeMode.END)
            texte.set_max_width_chars(28)
            texte.set_single_line_mode(True)
            contenu.add(texte)

    def afficher(self, etat):
        self.titre.set_text(etat.titre)
        self.detail.set_text(etat.detail)
        self.detail.set_tooltip_text(etat.detail if len(etat.detail) > 24 else None)
        for classe in ("repos", "attente", "actif"):
            self.point.get_style_context().remove_class(classe)
        style(self.point, etat.couleur)


class Suivi(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="org.thede.Peripheriques")
        self.sondes = []

    def do_activate(self):
        if self.get_windows():
            self.get_windows()[0].present()
            self.actualiser()
            return
        fenetre = Gtk.ApplicationWindow(application=self, title="Périphériques")
        fenetre.set_name("suivi")
        fenetre.set_icon_name("computer")
        Gtk.Settings.get_default().set_property("gtk-application-prefer-dark-theme", True)
        fenetre.set_default_size(620, 406)
        feuille = Gtk.CssProvider()
        feuille.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(fenetre.get_screen(), feuille,
                                                 Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        barre = Gtk.HeaderBar(title="Périphériques", subtitle="Actualisation toutes les 5 s",
                              show_close_button=True)
        bouton = Gtk.Button.new_from_icon_name("view-refresh-symbolic", Gtk.IconSize.BUTTON)
        bouton.set_tooltip_text("Actualiser (F5)")
        bouton.connect("clicked", lambda *_: self.actualiser())
        barre.pack_start(bouton)
        fenetre.set_titlebar(barre)
        grille = Gtk.Grid(row_spacing=10, column_spacing=10, column_homogeneous=True,
                          row_homogeneous=True, margin=14)
        defilement = Gtk.ScrolledWindow()
        defilement.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        defilement.add(grille)
        fenetre.add(defilement)
        for index, (nom, icone, fonction, source) in enumerate(SONDES):
            carte = Carte(nom, icone)
            grille.attach(carte, index % 2, index // 2, 1, 1)
            self.sondes.append(Sonde(fonction, source, carte.afficher))
        fenetre.connect("key-press-event", self.touche)
        fenetre.show_all()
        self.actualiser()
        self.timer = GLib.timeout_add_seconds(5, self.actualiser)

    def actualiser(self):
        for sonde in self.sondes:
            sonde.lancer()
        return GLib.SOURCE_CONTINUE

    def touche(self, fenetre, event):
        if event.keyval == Gdk.KEY_Escape:
            fenetre.close()
            return True
        if event.keyval == Gdk.KEY_F5:
            return self.actualiser()
        return False

    def do_shutdown(self):
        if hasattr(self, 'timer'):
            GLib.source_remove(self.timer)
        Gtk.Application.do_shutdown(self)


if __name__ == "__main__":
    raise SystemExit(Suivi().run())
