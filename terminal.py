"""Terminal The DE, VTE et GTK 3 sous X11."""
import copy
import os
from pathlib import Path
import pwd

import gi
gi.require_version("Vte", "2.91")
from interface import Gdk, Gio, GLib, Gtk, Pango, appliquer, bouton, colonne, defiler, style, texte
from gi.repository import Vte
import profils

CSS = b"""
#console, #console notebook, #console stack, #console .terminal {
  background: transparent; border: 0; box-shadow: none;
}
#console notebook header { background: #211d32; border: 0; }
#console tab { background: transparent; padding: 5px 13px; color: #cec5e2; }
#console tab:checked { background: #383253; box-shadow: inset 0 -2px #c099ff; color: white; }
#console tab button, #console headerbar button { padding: 1px 5px; background: transparent; border: 0; }
#console button:hover { background: #49405f; }
#console vte-terminal { padding: 10px 12px; }
#editeur colorbutton button { padding: 2px; min-height: 20px; }
#editeur colorswatch { min-width: 32px; min-height: 22px; }
"""


def rgba(hexadecimal):
    couleur = Gdk.RGBA()
    couleur.parse(hexadecimal)
    return couleur


def hexa(b):
    c = b.get_rgba()
    return "#" + "".join(f"{round(v * 255):02x}" for v in (c.red, c.green, c.blue))


def peindre(t, profil):
    fond = rgba(profil["fond"])
    if t.get_screen().is_composited() and t.get_screen().get_rgba_visual():
        fond.alpha = profil["opacite"] / 100
    t.set_colors(rgba(profil["texte"]), fond, list(map(rgba, profil["palette"])))
    t.set_color_cursor(rgba(profil["curseur"]))
    t.set_font(Pango.FontDescription.from_string(profil["police"]))


class Terminal(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="org.thede.Terminal", flags=Gio.ApplicationFlags.NON_UNIQUE)
        self.chemin = Path(GLib.get_user_config_dir()) / "the-de/terminal.json"
        self.profils, self.defaut = profils.charger(self.chemin)

    def do_activate(self):
        f = self.f = Gtk.ApplicationWindow(application=self, title="Terminal")
        f.set_name("console")
        f.set_icon_name("utilities-terminal")
        visuel = f.get_screen().get_rgba_visual()
        if visuel:
            f.set_visual(visuel)
        appliquer(f, CSS)
        f.set_position(Gtk.WindowPosition.CENTER)
        zone = (f.get_display().get_primary_monitor() or f.get_display().get_monitor(0)).get_workarea()
        f.set_default_size(min(830, zone.width - 80), min(480, zone.height - 96))
        barre = Gtk.HeaderBar(title="Terminal", show_close_button=True)
        f.set_titlebar(barre)
        plus = bouton("＋", self.onglet)
        plus.set_tooltip_text("Nouvel onglet (Ctrl+Maj+T)")
        barre.pack_start(plus)
        self.choix = Gtk.ComboBoxText()
        self.choix.set_tooltip_text("Profil de cet onglet")
        for nom in self.profils:
            self.choix.append(nom, nom)
        self.choix.connect("changed", self.selection)
        barre.pack_end(bouton("Profils", self.editer))
        barre.pack_end(self.choix)
        self.tabs = Gtk.Notebook(scrollable=True)
        self.tabs.connect("switch-page", self.basculer)
        f.add(self.tabs)
        f.connect("key-press-event", self.touche)
        f.connect("delete-event", lambda *_: not self.confirme(
            [self.tabs.get_nth_page(i) for i in range(self.tabs.get_n_pages())]))
        self.onglet()
        f.show_all()
        self.courant().grab_focus()

    def courant(self):
        return self.tabs.get_nth_page(self.tabs.get_current_page())

    def basculer(self, tabs, t, index):
        self.bascule = True
        self.choix.set_active_id(t.profil)
        self.bascule = False
        GLib.idle_add(t.grab_focus)

    def selection(self, combo):
        if not getattr(self, "bascule", False) and self.courant() and combo.get_active_id():
            t = self.courant()
            t.profil = combo.get_active_id()
            peindre(t, self.profils[t.profil])
            t.grab_focus()

    def onglet(self):
        precedent = self.courant()
        dossier = os.getcwd()
        if precedent and precedent.pid:
            try:
                dossier = os.readlink(f"/proc/{precedent.pid}/cwd")
                if not os.path.isdir(dossier):
                    dossier = str(Path.home())
            except OSError:
                pass
        t = Vte.Terminal()
        t.pid = None
        t.profil = precedent.profil if precedent else self.defaut
        t.set_scrollback_lines(20000)
        t.set_mouse_autohide(True)
        peindre(t, self.profils[t.profil])
        titre = "Dossier personnel" if Path(dossier) == Path.home() else Path(dossier).name or "/"
        nom = texte(titre, width_chars=20, max_width_chars=24, ellipsize=Pango.EllipsizeMode.MIDDLE)
        etiquette = Gtk.Box(spacing=8)
        etiquette.add(nom)
        etiquette.add(bouton("×", lambda: self.fermer(t)))
        etiquette.show_all()
        t.show()
        index = self.tabs.append_page(t, etiquette)
        self.tabs.set_tab_reorderable(t, True)
        self.tabs.set_current_page(index)
        t.connect("window-title-changed", lambda w: nom.set_text(w.get_window_title() or "Terminal"))
        t.connect("child-exited", lambda *_: self.retirer(t))
        t.connect("button-press-event", self.menu)
        shell = pwd.getpwuid(os.getuid()).pw_shell or "/bin/sh"

        def pret(term, pid, erreur, *args):
            if erreur:
                term.feed(("Impossible de démarrer le shell. " + erreur.message).encode())
            else:
                term.pid = pid

        t.spawn_async(Vte.PtyFlags.DEFAULT, dossier, [shell], None, GLib.SpawnFlags.DEFAULT,
                      None, None, -1, None, pret, None)

    def menu(self, t, evenement):
        if evenement.button != 3:
            return False
        menu = Gtk.Menu()
        for titre, action in (("Copier", lambda: t.copy_clipboard_format(Vte.Format.TEXT)),
                              ("Coller", t.paste_clipboard), ("Nouvel onglet", self.onglet),
                              ("Profils et couleurs", self.editer)):
            item = Gtk.MenuItem(label=titre)
            item.connect("activate", lambda _, a=action: a())
            menu.append(item)
        menu.show_all()
        menu.popup_at_pointer(evenement)
        self.popup = menu
        return True

    def retirer(self, t):
        n = self.tabs.page_num(t)
        if n >= 0:
            self.tabs.remove_page(n)
        if not self.tabs.get_n_pages():
            self.f.destroy()

    def confirme(self, onglets):
        def occupe(t):
            try:
                return t.pid and t.get_pty() and os.tcgetpgrp(t.get_pty().get_fd()) != t.pid
            except OSError:
                return True
        if len(onglets) == 1 and not occupe(onglets[0]):
            return True
        d = Gtk.MessageDialog(transient_for=self.f, modal=True, text="Fermer le terminal ?",
                              secondary_text="Les commandes en cours dans les onglets fermés seront interrompues.")
        d.add_button("Annuler", Gtk.ResponseType.CANCEL)
        d.add_button("Fermer", Gtk.ResponseType.ACCEPT)
        d.set_default_response(Gtk.ResponseType.CANCEL)
        resultat = d.run()
        d.destroy()
        return resultat == Gtk.ResponseType.ACCEPT

    def fermer(self, t):
        if self.confirme([t]):
            self.retirer(t)

    def touche(self, f, e):
        t = self.courant()
        if not t or not e.state & Gdk.ModifierType.CONTROL_MASK:
            return False
        if e.keyval in (Gdk.KEY_plus, Gdk.KEY_minus, Gdk.KEY_0):
            delta = .1 if e.keyval == Gdk.KEY_plus else -.1
            t.set_font_scale(1 if e.keyval == Gdk.KEY_0 else min(3, max(.5, t.get_font_scale()+delta)))
        elif e.keyval in (Gdk.KEY_Page_Up, Gdk.KEY_Page_Down):
            self.tabs.next_page() if e.keyval == Gdk.KEY_Page_Down else self.tabs.prev_page()
        elif e.state & Gdk.ModifierType.SHIFT_MASK:
            actions = {Gdk.KEY_t: self.onglet, Gdk.KEY_w: lambda: self.fermer(t),
                       Gdk.KEY_c: lambda: t.copy_clipboard_format(Vte.Format.TEXT), Gdk.KEY_v: t.paste_clipboard,
                       Gdk.KEY_p: self.editer}
            action = actions.get(Gdk.keyval_to_lower(e.keyval))
            if not action:
                return False
            action()
        else:
            return False
        return True

    def editer(self):
        t = self.courant()
        if not t:
            return
        initial = t.profil
        p = copy.deepcopy(self.profils[initial])
        d = Gtk.Dialog(title="Profils du terminal", transient_for=self.f, modal=True, use_header_bar=True)
        style(d, "thede")
        d.set_name("editeur")
        d.set_default_size(488, min(504, max(308, self.f.get_allocated_height())))
        d.add_button("Annuler", Gtk.ResponseType.CANCEL)
        style(d.add_button("Enregistrer", Gtk.ResponseType.OK), "primaire")
        cadre = colonne(spacing=10, margin=16)
        d.get_content_area().pack_start(defiler(cadre), True, True, 0)
        nom = Gtk.Entry(text=initial, max_length=48)
        cadre.add(texte("Profil · change le nom pour créer une copie", "section"))
        cadre.add(nom)
        options = Gtk.Box(spacing=12)
        couleurs = {}

        def couleur(valeur):
            b = Gtk.ColorButton(rgba=rgba(valeur))
            b.connect("color-set", lambda *_: actualiser())
            return b

        for cle in ("texte", "fond", "curseur"):
            options.add(texte(cle.capitalize(), "petit"))
            couleurs[cle] = couleur(p[cle])
            options.add(couleurs[cle])
        cadre.add(options)
        opacite = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 30, 100, 1)
        opacite.set_value(p["opacite"])
        opacite.set_value_pos(Gtk.PositionType.RIGHT)
        opacite.connect("value-changed", lambda *_: actualiser())
        ligne = Gtk.Box(spacing=12)
        ligne.add(texte("Opacité (%)"))
        ligne.pack_start(opacite, True, True, 0)
        cadre.add(ligne)
        cadre.add(texte("Palette ANSI", "section"))
        grille = Gtk.Grid(row_spacing=5, column_spacing=6, column_homogeneous=True)
        palette = [couleur(c) for c in p["palette"]]
        for i, b in enumerate(palette):
            b.set_tooltip_text("Couleur " + str(i))
            grille.attach(b, i%8, i//8, 1, 1)
        cadre.add(grille)
        police = Gtk.FontButton(font=p["police"], use_font=True)
        police.connect("font-set", lambda *_: actualiser())
        cadre.add(police)
        defaut = Gtk.CheckButton(label="Utiliser au démarrage", active=initial == self.defaut)
        defaut.set_sensitive(initial != self.defaut)
        nom.connect("changed", lambda champ: defaut.set_sensitive(champ.get_text().strip() != self.defaut))
        cadre.add(defaut)
        avertissement = texte("", "alerte", wrap=True, max_width_chars=44)
        cadre.add(avertissement)

        def actualiser():
            p.update({c: hexa(b) for c, b in couleurs.items()}, opacite=int(opacite.get_value()),
                     palette=[hexa(b) for b in palette], police=police.get_font())
            if self.tabs.page_num(t) >= 0:
                peindre(t, p)

        d.show_all()
        while d.run() == Gtk.ResponseType.OK:
            nouveau = nom.get_text().strip()
            if not nouveau or (nouveau != initial and nouveau in self.profils):
                avertissement.set_text("Choisis un nom disponible.")
                continue
            actualiser()
            par_defaut = nouveau if defaut.get_active() else self.defaut
            try:
                profils.enregistrer(self.chemin, {**self.profils, nouveau: p}, par_defaut,
                                    attendus=(self.profils, self.defaut))
            except (OSError, ValueError) as err:
                avertissement.set_text(str(err))
                continue
            if nouveau not in self.profils:
                self.choix.append(nouveau, nouveau)
            self.profils[nouveau] = p
            self.defaut = par_defaut
            t.profil = nouveau
            self.choix.set_active_id(nouveau)
            break
        d.destroy()
        for i in range(self.tabs.get_n_pages()):
            page = self.tabs.get_nth_page(i)
            peindre(page, self.profils[page.profil])
        if self.courant():
            self.courant().grab_focus()


if __name__ == "__main__":
    raise SystemExit(Terminal().run())
