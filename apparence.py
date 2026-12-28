"""Centre de personnalisation de The DE, réglages Xfce de la session courante."""
import os
from pathlib import Path
import subprocess

from interface import GdkPixbuf, Gio, GLib, Gtk, bouton, colonne, defiler, fenetre, style, texte
from paysage import PAYSAGES, dessiner

BUREAU = "xfce4-desktop"
STYLE = "/desktop-icons/style"
COMPOSANTS = (
    ("Applications GTK", "xsettings", "/Net/ThemeName", "Adwaita-dark", "themes", "gtk-3.0/gtk.css"),
    ("Bordures des fenêtres", "xfwm4", "/general/theme", "Default", "themes", "xfwm4/themerc"),
    ("Icônes", "xsettings", "/Net/IconThemeName", "Adwaita", "icons", "index.theme"),
    ("Pointeur", "xsettings", "/Gtk/CursorThemeName", "default", "icons", "cursors"),
)


def choix(dossier, marque, actuel):
    noms = {actuel}
    if marque.startswith("gtk"):
        noms.update(("Adwaita", "Adwaita-dark", "HighContrast"))
    racines = [Path(GLib.get_user_data_dir()), *map(Path, GLib.get_system_data_dirs())]
    for base in [Path.home()/("."+dossier), *(r/dossier for r in racines)]:
        try:
            for chemin in base.iterdir():
                if (chemin/marque).exists() and chemin.name != "hicolor":
                    noms.add(chemin.name)
        except OSError:
            continue
    return sorted(noms, key=str.casefold)


class Reglages:
    def __init__(self):
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION)
        self.valeurs = {}
        for canal in (BUREAU, "xsettings", "xfwm4"):
            resultat = self.appel("GetAllProperties", "(ss)", canal, "/")
            self.valeurs[canal] = resultat.unpack()[0]

    def appel(self, action, signature, *args):
        return self.bus.call_sync("org.xfce.Xfconf", "/org/xfce/Xfconf", "org.xfce.Xfconf",
                                  action, GLib.Variant(signature, args), None,
                                  Gio.DBusCallFlags.NONE, 2000, None)

    def ecrire(self, canal, cle, valeur):
        if self.valeurs[canal].get(cle) != valeur:
            v = GLib.Variant("i" if isinstance(valeur, int) else "s", valeur)
            self.appel("SetProperty", "(ssv)", canal, cle, v)
            self.valeurs[canal][cle] = valeur


class Apparence(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="org.thede.Apparence")

    def do_activate(self):
        if self.get_windows():
            self.f.present()
            return
        self.f = fenetre(self, "Thèmes et bureau", "preferences-desktop-theme", (740, 516))
        corps = colonne(spacing=12, margin_start=22, margin_end=22, margin_top=16, margin_bottom=12)
        racine = colonne()
        self.f.add(racine)
        racine.pack_start(defiler(corps), True, True, 0)
        self.message = texte("", "secondaire", "petit", wrap=True, max_width_chars=48)
        bas = Gtk.Box(spacing=10, margin=14)
        bas.pack_start(self.message, True, True, 0)
        valider = bouton("Appliquer", self.appliquer, "primaire")
        bas.pack_end(valider, False, False, 0)
        bas.pack_end(bouton("Réglages Xfce", self.xfce), False, False, 0)
        racine.add(Gtk.Separator())
        racine.add(bas)
        try:
            self.reg = Reglages()
        except GLib.Error as err:
            self.message.set_text(err.message)
            valider.set_sensitive(False)
            self.f.show_all()
            return
        bureau = self.reg.valeurs[BUREAU]
        self.fonds = [p for p in bureau if p.startswith("/backdrop/") and p.endswith("/workspace0/last-image")]
        self.paysage = None
        self.choix_fond = {}
        self.dossier = (Path(__file__).parent if os.environ.get("THE_DE_XEPHYR")
                        else Path(GLib.get_user_config_dir()))
        corps.add(texte("Paysages", "section"))
        galerie = Gtk.Box(spacing=12, homogeneous=True)
        for nom in PAYSAGES:
            fichier = self.dossier / (nom + ".svg")
            b = Gtk.ToggleButton()
            interieur = colonne(spacing=5)
            if not fichier.exists():
                dessiner(fichier, nom)
            image = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(fichier), 180, 98, True)
            interieur.add(Gtk.Image.new_from_pixbuf(image))
            interieur.add(texte(nom, xalign=.5))
            b.add(interieur)
            b.set_active(bool(self.fonds) and all(bureau[p] == str(fichier) for p in self.fonds))
            b.connect("clicked", self.selection, nom)
            self.choix_fond[nom] = b
            galerie.add(b)
        corps.add(galerie)
        corps.add(texte("Composants du thème", "section"))
        grille = Gtk.Grid(row_spacing=10, column_spacing=22, column_homogeneous=True)
        self.combos = []
        for i, (nom, canal, cle, defaut, dossier, marque) in enumerate(COMPOSANTS):
            actuel = self.reg.valeurs[canal].get(cle) or defaut
            combo = Gtk.ComboBoxText(hexpand=True)
            for valeur in choix(dossier, marque, actuel):
                combo.append(valeur, valeur)
            combo.set_active_id(actuel)
            self.combos.append((canal, cle, combo))
            ligne = Gtk.Box(spacing=12)
            ligne.pack_start(texte(nom, "petit"), False, False, 0)
            ligne.pack_end(combo, False, False, 0)
            grille.attach(ligne, i%2, i//2, 1, 1)
        corps.add(grille)
        corps.add(Gtk.Separator())
        ligne = Gtk.Box(spacing=10)
        desc = colonne(spacing=3)
        desc.add(texte("Icônes sur le bureau", "section"))
        desc.add(texte("Masquer les icônes conserve tous tes fichiers.", "secondaire", "petit"))
        self.icones = Gtk.Switch(active=bureau.get(STYLE, 2) != 0, valign=Gtk.Align.CENTER)
        ligne.add(desc)
        ligne.pack_end(self.icones, False, False, 0)
        corps.add(ligne)
        self.message.set_text("Les thèmes proposés sont ceux de ta machine.")
        self.f.show_all()

    def selection(self, b, nom):
        if getattr(self, "selection_en_cours", False):
            return
        self.selection_en_cours = True
        self.paysage = nom if b.get_active() else None
        for autre, bouton in self.choix_fond.items():
            bouton.set_active(autre == self.paysage)
        self.selection_en_cours = False
        self.message.set_text("Fond sélectionné · " + nom if self.paysage else "Fond actuel conservé.")

    def appliquer(self):
        try:
            if self.paysage and not self.fonds:
                self.message.set_text("Aucun écran configuré dans Xfce. Ouvre les paramètres du bureau.")
                return
            for canal, cle, combo in self.combos:
                self.reg.ecrire(canal, cle, combo.get_active_id())
            if self.paysage:
                for cle in self.fonds:
                    self.reg.ecrire(BUREAU, cle, str(self.dossier / (self.paysage + ".svg")))
            self.reg.ecrire(BUREAU, STYLE, 2 if self.icones.get_active() else 0)
            self.message.set_text("Réglages appliqués à cette session.")
        except GLib.Error as err:
            self.message.set_text("Réglages incomplets. " + err.message)

    def xfce(self):
        subprocess.Popen(["xfce4-appearance-settings"])


if __name__ == "__main__":
    raise SystemExit(Apparence().run())
