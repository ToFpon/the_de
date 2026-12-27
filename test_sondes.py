"""Tests déterministes sans écran, sans matériel et sans accès réseau."""
import threading
import unittest
from unittest.mock import patch

from gi.repository import GLib

import sondes


class SourcesTest(unittest.TestCase):
    def test_table_locale_et_distante(self):
        lignes = [
            "1 0 8:1 / / rw - ext4 /dev/sda1 rw",
            "2 1 8:1 /home /bis rw - ext4 /dev/sda1 rw",
            "3 1 7:0 / /snap rw - squashfs /dev/loop0 ro",
            "4 1 0:23 / /mnt/a rw - cifs //nas/a rw",
            "5 1 0:30 / /mnt/b rw - nfs4 nas:/b rw",
            "6 1 8:16 / /media/usb rw - vfat /dev/sdb rw",
            "7 1 0:4 / /run/user/1000/gvfs rw - fuse.gvfsd-fuse gvfsd-fuse rw",
            "ligne incomplète",
        ]
        self.assertEqual(sondes.montages(lignes), (2, 2))
        self.assertEqual(sondes.montages(lignes[:3]), (1, 0))

    @patch("sondes.proprietes")
    def test_etats(self, lire):
        lire.return_value = {"State": 70, "PrimaryConnectionType": "802-11-wireless"}
        self.assertEqual(sondes.reseau().detail, "Wi-Fi")
        lire.return_value = {"State": 20}
        self.assertEqual(sondes.reseau().titre, "Déconnecté")
        lire.return_value = {"IsPresent": True, "State": 2, "Percentage": 63.1}
        self.assertEqual(sondes.energie().titre, "63 %")
        lire.return_value = {"IsPresent": False}
        self.assertEqual(sondes.energie().titre, "Sans batterie")

    @patch("sondes.lire")
    def test_casque(self, lire):
        lire.return_value = {
            "/a": {"org.bluez.Adapter1": {"Powered": True}},
            "/b": {"org.bluez.Device1": {"Alias": "Casque", "Connected": True}},
        }
        self.assertEqual(sondes.bluetooth().detail, "Casque")
        lire.return_value["/b"]["org.bluez.Device1"]["Connected"] = False
        self.assertEqual(sondes.bluetooth().detail, "Aucun appareil connecté")

    @patch("sondes.commande")
    def test_sorties(self, cmd):
        cmd.return_value = '[{"state":"RUNNING", "description":"Casque"}]'
        self.assertEqual(sondes.audio().titre, "Lecture en cours")
        cmd.return_value = "Monitors: 2\n 0: +*eDP 1920x1080 eDP\n 1: +DP 1280x720 DP"
        self.assertEqual(sondes.ecrans().detail, "eDP · DP")


class ReactiviteTest(unittest.TestCase):
    def attendre(self, condition):
        boucle = GLib.MainLoop()
        def verifier():
            if condition():
                boucle.quit()
            return True

        controle = GLib.timeout_add(5, verifier)
        limite = GLib.timeout_add(2000, lambda: boucle.quit() or True)
        boucle.run()
        GLib.source_remove(controle)
        GLib.source_remove(limite)
        self.assertTrue(condition(), "Échéance du test dépassée")

    def test_blocage_reponse_tardive_et_reprise(self):
        passage = threading.Event()
        appels, lent, rapide = [], [], []

        def bloquer():
            appels.append(1)
            if len(appels) == 1:
                passage.wait(5)
                return sondes.Etat("Périmé", "")
            return sondes.Etat("Revenu", "")

        a = sondes.Sonde(bloquer, "factice", lent.append, delai=100)
        b = sondes.Sonde(lambda: sondes.Etat("OK", ""), "rapide", rapide.append)
        a.lancer()
        b.lancer()
        try:
            self.attendre(lambda: lent and rapide)
            self.assertEqual(rapide[0].titre, "OK")
            self.assertEqual(lent[0].titre, "Délai dépassé")
            for _ in range(10):
                a.lancer()
            self.assertEqual(len(appels), 1)
        finally:
            passage.set()
        self.attendre(lambda: not a.occupee)
        self.assertEqual(len(lent), 1)
        a.lancer()
        self.attendre(lambda: not a.occupee)
        self.assertEqual([etat.titre for etat in lent], ["Délai dépassé", "Revenu"])

    def test_commande_absente(self):
        def absent():
            raise FileNotFoundError()

        resultats = []
        a = sondes.Sonde(absent, "pactl", resultats.append)
        a.lancer()
        self.attendre(lambda: not a.occupee)
        self.assertEqual(resultats[0], sondes.indisponible("pactl"))
