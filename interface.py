"""Petits éléments communs aux outils GTK 3 de The DE."""
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk, Pango

CSS = b"""
.thede { background: #171425; color: #fbf9ff; }
.thede headerbar { background: #29233d; color: #fcfaff; box-shadow: none; border: 0; }
.thede headerbar .subtitle, .thede .secondaire { color: #c5bed9; }
.thede headerbar button { color: white; }
.thede .titre { font-size: 15pt; font-weight: bold; }
.thede .section { font-size: 11pt; font-weight: bold; color: #d3baff; }
.thede .petit { font-size: 9pt; }
.thede .succes { color: #88e8cd; }
.thede .alerte { color: #ffce91; }
.thede .bloc { background: #252036; border-radius: 14px; border: 1px solid #413857; }
.thede button, .thede entry { background: #302940; border: 1px solid #524569;
  color: #fcfaff; border-radius: 10px; text-shadow: none; box-shadow: none; min-height: 26px; }
.thede button { padding: 4px 11px; }
.thede button:hover { background: #45395e; }
.thede button:focus, .thede entry:focus { border-color: #ba9af7; }
.thede button:checked, .thede button.primaire { background: #7045c6; border-color: #926bdb; }
.thede button.primaire:hover { background: #8656d8; }
.thede button:disabled { color: #958aa7; background: #282237; }
.thede button.danger { color: #ffb6bc; }
.thede headerbar button.titlebutton { border: 0; background: transparent; padding: 0 4px; }
.thede headerbar button.titlebutton:hover { background: #51416f; }
.thede separator { background: #413854; min-height: 1px; }
.thede scrolledwindow, .thede viewport { background: transparent; border: 0; }
"""


def style(objet, *classes):
    for classe in classes:
        objet.get_style_context().add_class(classe)
    return objet


def texte(titre, *classes, **options):
    return style(Gtk.Label(label=titre, xalign=options.pop("xalign", 0), **options), *classes)


def colonne(**options):
    return Gtk.Box(orientation=Gtk.Orientation.VERTICAL, **options)


def bouton(texte, action, *classes):
    b = style(Gtk.Button(label=texte), *classes)
    b.connect("clicked", lambda *_: action())
    return b


def appliquer(fenetre, extra=b""):
    style(fenetre, "thede")
    feuille = Gtk.CssProvider()
    feuille.load_from_data(CSS + extra)
    Gtk.StyleContext.add_provider_for_screen(fenetre.get_screen(), feuille,
                                             Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)


def fenetre(app, titre, icone, taille):
    f = Gtk.ApplicationWindow(application=app, title=titre)
    f.set_icon_name(icone)
    appliquer(f)
    f.set_position(Gtk.WindowPosition.CENTER)
    barre = Gtk.HeaderBar(title=titre, show_close_button=True)
    f.set_titlebar(barre)
    moniteur = f.get_display().get_primary_monitor() or f.get_display().get_monitor(0)
    zone = moniteur.get_workarea()
    f.set_default_size(min(taille[0], zone.width - 44), min(taille[1], max(300, zone.height - 96)))
    f.connect("key-press-event", lambda w, e: w.close() if e.keyval == Gdk.KEY_Escape else False)
    return f


def defiler(contenu):
    cadre = Gtk.ScrolledWindow()
    cadre.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    cadre.add(contenu)
    return cadre
