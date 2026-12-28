"""Sélection locale par utilisateur. Aucun accès réseau, aucune commande système."""
import os
from pathlib import Path
import threading

from interface import GdkPixbuf, GLib, Gtk, bouton, colonne, fenetre, style, texte
import versions as v


class Versions(Gtk.Application):
    def __init__(self, session):
        super().__init__(application_id="org.thede.Versions." + ("Session" if session else "Essai"))
        self.session = session
        self.magasin = v.depot(session)
        self.origine = v.BASE if session else v.RACINE

    def do_activate(self):
        if self.get_windows():
            self.f.present()
            return
        self.f = fenetre(self, "Versions de The DE", "system-software-update", (640, 386))
        self.contenu = colonne(spacing=15, margin=20)
        self.f.add(self.contenu)
        haut = Gtk.Box(spacing=14)
        logo = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(v.RACINE / "icones/iris.svg"), 52, 52, True)
        haut.add(Gtk.Image.new_from_pixbuf(logo))
        titres = colonne(spacing=3)
        titres.add(texte("Session X11" if self.session else "Bureau d’essai", "titre"))
        titres.add(texte("Le bureau ouvert continue à utiliser sa version.", "secondaire"))
        haut.pack_start(titres, True, True, 0)
        haut.add(bouton("Actualiser", self.actualiser))
        self.contenu.add(haut)
        self.liste = colonne(spacing=8)
        self.contenu.add(self.liste)
        self.message = texte("", "secondaire", wrap=True, max_width_chars=62, yalign=.5)
        self.contenu.pack_start(self.message, True, True, 0)
        actions = Gtk.Box(spacing=8)
        self.revenir = bouton("Revenir à la précédente", self.retour)
        actions.add(self.revenir)
        actions.pack_end(bouton("Choisir un dossier…", self.choisir, "primaire"), False, False, 0)
        self.contenu.add(actions)
        self.actualiser()
        self.f.show_all()

    def tache(self, travail, suite):
        self.contenu.set_sensitive(False)
        self.message.set_text("Vérification des fichiers…")

        def terminer(resultat, erreur):
            if self.get_windows():
                self.contenu.set_sensitive(True)
                if erreur:
                    self.message.set_text(erreur[:250])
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

    def actualiser(self, *_):
        def lire():
            selection = v.etat(self.magasin)
            return selection, v.prochaine(self.session, self.origine)

        def remplir(resultat):
            self.selection, prochaine = resultat
            active, ancienne = self.selection
            for ligne in self.liste.get_children():
                ligne.destroy()
            for rang, identifiant in (("Sélection", active), ("Précédente", ancienne)):
                ligne = style(Gtk.Box(), "bloc")
                corps = Gtk.Box(margin=16, spacing=12)
                ligne.add(corps)
                corps.add(texte(rang, "section", width_chars=14))
                if identifiant:
                    corps.add(texte(identifiant[:16], selectable=True))
                else:
                    corps.add(texte("Version fournie" if rang == "Sélection" else "Aucune", "secondaire"))
                if (identifiant and prochaine == self.magasin/identifiant) or (not active and rang == "Sélection"):
                    corps.pack_end(texte("Prochain lancement", "succes", "petit"), False, False, 0)
                self.liste.add(ligne)
            self.liste.show_all()
            self.revenir.set_sensitive(bool(ancienne))
            if active and prochaine != self.magasin/active:
                self.message.set_text("Sélection endommagée. Repli sur la version " +
                                      ("fournie." if prochaine == self.origine else "précédente."))
            elif self.session:
                self.message.set_text("Le changement prendra effet à la prochaine connexion à The DE.")
            else:
                self.message.set_text("Lance essayer.py avec --active pour utiliser la sélection dans Xephyr.")
        self.tache(lire, remplir)

    def confirmer(self, source, identifiant):
        if source is not None:
            action = "Préparer cette version"
            message = (f"{source}\n\nEmpreinte SHA-256\n{identifiant}\n\n"
                       "Ce code sera exécuté avec tes droits. Choisis uniquement un dossier de confiance. "
                       "L’empreinte vérifie le contenu, elle ne garantit pas sa provenance.")
        else:
            action = "Revenir à la précédente"
            message = "La version actuelle restera disponible. Tes réglages seront conservés."
        d = Gtk.MessageDialog(transient_for=self.f, modal=True, text=action + " ?", secondary_text=message)
        d.add_button("Annuler", Gtk.ResponseType.CANCEL)
        d.add_button(action, Gtk.ResponseType.OK)
        d.set_default_response(Gtk.ResponseType.CANCEL)
        reponse = d.run()
        d.destroy()
        if reponse == Gtk.ResponseType.OK:
            self.tache(lambda: v.choisir(self.magasin, source, self.origine, attendus=self.selection,
                                         empreinte_attendue=identifiant), self.actualiser)
        else:
            self.actualiser()

    def retour(self):
        self.confirmer(None, None)

    def choisir(self):
        if self.session and not (v.BASE/"ouvrir.py").is_file():
            self.message.set_text("Installe d’abord le paquet de base qui inclut ouvrir.py.")
            return
        d = Gtk.FileChooserDialog(title="Dossier local de The DE", transient_for=self.f,
                                  action=Gtk.FileChooserAction.SELECT_FOLDER, modal=True, local_only=True)
        d.add_button("Annuler", Gtk.ResponseType.CANCEL)
        d.add_button("Vérifier", Gtk.ResponseType.OK)
        source = d.get_filename() if d.run() == Gtk.ResponseType.OK else None
        d.destroy()
        if source:
            chemin = Path(source).resolve()
            self.tache(lambda: v.empreinte(chemin), lambda empreinte: self.confirmer(chemin, empreinte))


def afficher(session):
    if os.geteuid() == 0:
        raise SystemExit("Utiliser le compte de la session, sans sudo.")
    Versions(session).run([])


if __name__ == "__main__":
    afficher(os.environ.get("DESKTOP_SESSION") == "the-de" and not os.environ.get("THE_DE_XEPHYR"))
