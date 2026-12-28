"""Gestionnaire de noyaux Debian et Ubuntu de The DE."""
import shlex
import threading

from interface import GLib, Gtk, Pango, bouton, colonne, defiler, fenetre, style, texte
import gestion_noyaux as systeme


ACTIONS = {"install": "Installer", "remove": "Retirer", "boot": "Essayer au prochain démarrage"}


class Noyaux(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="org.thede.Noyaux")
        self.inv = None
        self.occupe = False

    def do_activate(self):
        if self.get_windows():
            self.f.present()
            return
        self.f = fenetre(self, "Noyaux Linux", "computer", (760, 526))
        cadre = colonne(spacing=14, margin=18)
        self.f.add(cadre)
        bloc = style(colonne(), "bloc")
        haut = Gtk.Box(margin=16, spacing=12)
        bloc.add(haut)
        haut.add(Gtk.Image.new_from_icon_name("computer-symbolic", Gtk.IconSize.DIALOG))
        info = colonne(spacing=5)
        info.add(texte("Noyau en cours", "section"))
        self.actif = texte(systeme.ACTIF, "titre", ellipsize=Pango.EllipsizeMode.END, max_width_chars=32)
        info.add(self.actif)
        haut.pack_start(info, True, True, 0)
        self.mode = texte("Simulation" if not systeme.NATIVE else "Session native",
                          "alerte" if not systeme.NATIVE else "succes")
        haut.pack_end(self.mode, False, False, 0)
        cadre.add(bloc)
        barre = Gtk.Box(spacing=8)
        self.filtre = Gtk.ComboBoxText()
        for nom in ("Installés", "Disponibles"):
            self.filtre.append_text(nom)
        self.filtre.set_active(0)
        self.filtre.connect("changed", self.afficher)
        barre.add(self.filtre)
        self.entree = Gtk.SearchEntry(placeholder_text="Filtrer par version ou variante…")
        self.entree.connect("search-changed", self.afficher)
        barre.pack_start(self.entree, True, True, 0)
        barre.add(bouton("Actualiser", self.charger))
        cadre.add(barre)
        self.liste = colonne(spacing=7, margin_end=6)
        self.scroll = defiler(self.liste)
        cadre.pack_start(self.scroll, True, True, 0)
        self.message = texte("", "secondaire", "petit", wrap=True, max_width_chars=76)
        cadre.add(self.message)
        self.f.show_all()
        self.charger()

    def tache(self, travail, suite):
        if self.occupe:
            return
        self.occupe = True
        self.liste.set_sensitive(False)
        self.message.set_text("Vérification en cours…")

        def terminer(resultat, erreur):
            self.occupe = False
            if self.get_windows():
                self.liste.set_sensitive(True)
                if erreur:
                    self.message.set_text(erreur[:300])
                else:
                    suite(resultat)
            return False

        def lancer():
            try:
                valeur = travail()
            except Exception as e:
                GLib.idle_add(terminer, None, str(e))
            else:
                GLib.idle_add(terminer, valeur, "")

        threading.Thread(target=lancer, daemon=True).start()

    def charger(self):
        def charge(inv):
            self.inv = inv
            self.actif.set_text(inv.actif)
            if inv.exemple:
                self.mode.set_text("Démonstration · données fictives")
            self.afficher()
        self.tache(systeme.inventaire, charge)

    def afficher(self, *_):
        if not self.inv or self.occupe:
            return
        inv = self.inv
        for widget in self.liste.get_children():
            widget.destroy()
        installes = self.filtre.get_active() == 0
        noms = inv.installes if installes else inv.catalogue - inv.installes
        filtre = self.entree.get_text().strip().casefold()
        noms = [p for p in noms if filtre in p.casefold()]
        noms.sort(key=lambda p: (systeme.version(p) == inv.actif, systeme.cle(p)), reverse=True)
        self.scroll.get_vadjustment().set_value(0)
        self.remplir(noms, installes)
        if not noms:
            self.liste.add(texte("Aucune image correspondante.", "secondaire", margin=12))
        self.liste.show_all()
        if not systeme.NATIVE:
            note = "Mode simulation. Tu peux examiner les opérations sans modifier le système."
        else:
            note = "Un noyau actif et un secours sont conservés. Une installation peut changer le démarrage par défaut."
        if installes and not inv.entrees:
            note += " Sélection GRUB indisponible sur cette configuration."
        self.message.set_text((inv.remarque + " " + note).strip())

    def remplir(self, noms, installes):
        for paquet in noms[:24]:
            v = systeme.version(paquet)
            bloc = style(Gtk.Box(), "bloc")
            ligne = Gtk.Box(spacing=8, margin=11)
            bloc.pack_start(ligne, True, True, 0)
            details = colonne(spacing=3)
            details.add(texte(v, "section", max_width_chars=26, ellipsize=Pango.EllipsizeMode.END))
            details.set_tooltip_text(paquet)
            ligne.pack_start(details, True, True, 0)

            def ajouter(action, paquet=paquet):
                classe = {"remove": "danger", "install": "primaire", "boot": "essai"}[action]
                b = bouton(ACTIONS[action], lambda: self.revoir(action, paquet), classe)
                ligne.add(b)
                return b

            if v == self.inv.actif:
                details.add(texte("En cours d’utilisation", "succes", "petit"))
            elif installes:
                details.add(texte("Installé" if v in self.inv.complets else "Fichiers de démarrage à vérifier",
                                  "secondaire", "petit"))
                if v in self.inv.entrees and v in self.inv.complets:
                    ajouter("boot")
                b = ajouter("remove")
                if not self.inv.retirer(paquet):
                    b.set_sensitive(False)
                    b.set_tooltip_text("Le noyau actif et un noyau de secours complet doivent rester disponibles.")
            else:
                details.add(texte("Catalogue APT", "secondaire", "petit"))
                ajouter("install")
            self.liste.add(bloc)
        if len(noms) > 24:
            def suite(b):
                b.destroy()
                self.remplir(noms[24:], installes)
                self.liste.show_all()
            b = Gtk.Button(label="Afficher la suite")
            b.connect("clicked", suite)
            self.liste.add(b)

    def revoir(self, action, paquet):
        self.tache(lambda: systeme.preparer(self.inv, action, paquet),
                   lambda proposition: self.confirmer(action, paquet, proposition))

    def confirmer(self, action, paquet, proposition):
        cmd, rapport = proposition
        d = Gtk.Dialog(title=ACTIONS[action], transient_for=self.f, modal=True, use_header_bar=True)
        style(d, "thede")
        d.set_default_size(580, 368)
        d.add_button("Annuler" if systeme.NATIVE else "Fermer", Gtk.ResponseType.CANCEL)
        if systeme.NATIVE:
            d.add_button(ACTIONS[action], Gtk.ResponseType.ACCEPT)
        d.set_default_response(Gtk.ResponseType.CANCEL)
        contenu = d.get_content_area()
        contenu.set_border_width(16)
        contenu.set_spacing(12)
        contenu.add(texte("Linux " + systeme.version(paquet), "titre"))
        avertissement = ("La commande sera ouverte dans le terminal avec sudo." if systeme.NATIVE else
                         "Simulation uniquement. Aucun changement ne sera effectué.")
        contenu.add(texte(avertissement, "alerte", wrap=True))
        corps = texte(shlex.join(cmd) + "\n\n" + rapport, wrap=True, selectable=True,
                      wrap_mode=Pango.WrapMode.WORD_CHAR, max_width_chars=64, yalign=0)
        contenu.pack_start(defiler(corps), True, True, 0)
        d.show_all()
        reponse = d.run()
        d.destroy()
        if systeme.NATIVE and reponse == Gtk.ResponseType.ACCEPT:
            self.tache(lambda: systeme.executer(action, paquet, proposition),
                       lambda _: self.message.set_text("Vérifie le résultat dans le terminal, puis actualise la liste."))
        else:
            self.afficher()


if __name__ == "__main__":
    raise SystemExit(Noyaux().run())
