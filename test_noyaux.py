"""Ces essais ne lancent ni APT, ni dpkg, ni GRUB."""
import unittest
from unittest.mock import patch

import gestion_noyaux as n


class NoyauxTest(unittest.TestCase):
    def setUp(self):
        self.versions = ["6.8.0-" + i + "-generic" for i in ("52", "51", "50", "53")]
        self.actif, self.secours, self.vieux, self.dispo = ["linux-image-" + v for v in self.versions]
        self.inv = n.Inventaire({self.actif, self.secours, self.vieux}, {self.dispo},
                                set(self.versions[:3]), {}, self.versions[0])

    def test_images(self):
        debian = "linux-image-6.12.63+deb13-amd64"
        liste = ["linux-image-amd64", "linux-image-generic", self.actif + "-dbg",
                 self.actif, debian, "linux-image-6.8.0-1;echo", "linux-headers-6.8.0-1"]
        self.assertEqual(n.images(liste), {self.actif, debian})
        self.assertGreater(n.cle(self.actif), n.cle("linux-image-6.8.0-9-generic"))

    def test_secours_et_actif(self):
        self.assertTrue(self.inv.retirer(self.vieux))
        self.assertFalse(self.inv.retirer(self.actif))
        self.inv.complets.remove(n.version(self.secours))
        with self.assertRaises(ValueError):
            n.preparer(self.inv, "remove", self.vieux)
        self.inv.complets.remove(self.inv.actif)
        self.assertFalse(self.inv.retirer(self.secours))

    def test_changements_imprevus(self):
        for rapport in ("", "Remv " + self.vieux + "\nRemv linux-generic",
                        "Remv " + self.vieux + "\nInst autre"):
            with self.assertRaises(ValueError):
                n.controler(rapport, "remove", self.vieux)
        with self.assertRaises(ValueError):
            n.controler("Inst " + self.dispo + "\nRemv linux-image-generic", "install", self.dispo)

    @patch("gestion_noyaux.lire")
    def test_commandes_ciblees(self, lire):
        lire.return_value = "Remv " + self.vieux + " [1.0]"
        cmd, _ = n.preparer(self.inv, "remove", self.vieux)
        self.assertEqual(cmd, ["/usr/bin/dpkg", "--remove", self.vieux])
        lire.return_value = "Inst " + self.dispo + ":amd64 (1.0)"
        cmd, _ = n.preparer(self.inv, "install", self.dispo)
        lire.assert_called_with(n.APT, "--simulate", "install", self.dispo, delai=40)
        self.assertEqual(cmd, [n.APT, "--no-remove", "install", self.dispo])

    def test_aucun_lancement_en_simulation(self):
        with patch.object(n, "NATIVE", False), patch.object(n.subprocess, "Popen") as ouvrir:
            with self.assertRaises(ValueError):
                n.executer("remove", self.vieux, None)
            ouvrir.assert_not_called()

    def test_revalidation(self):
        with patch.object(n, "NATIVE", True), patch.object(n.Path, "is_file", return_value=True), \
                patch.object(n, "inventaire", return_value=self.inv), \
                patch.object(n, "lire", return_value="Inst " + self.dispo), \
                patch.object(n.subprocess, "Popen") as ouvrir:
            with self.assertRaises(ValueError):
                n.executer("install", self.dispo, ([], "Autre état"))
            ouvrir.assert_not_called()

    def test_grub(self):
        cfg = """  save_env next_entry
menuentry 'Linux' $menuentry_id_option 'gnulinux-simple-abc' {
}
submenu 'Options' $menuentry_id_option 'gnulinux-advanced-abc' {
  menuentry 'Secours' $menuentry_id_option 'gnulinux-6.8.0-51-generic-recovery-abc' {
  }
  menuentry 'Linux' $menuentry_id_option 'gnulinux-6.8.0-51-generic-advanced-abc' {
  }
}
"""
        attendu = "gnulinux-advanced-abc>gnulinux-6.8.0-51-generic-advanced-abc"
        self.assertEqual(n.menu_grub(cfg), {self.versions[1]: attendu})
        self.assertFalse(n.menu_grub(cfg.replace("save_env next_entry", "")))
        self.assertFalse(n.menu_grub(cfg + cfg))
        with self.assertRaises(ValueError):
            n.preparer(self.inv, "boot", self.secours)
        self.inv.entrees = n.menu_grub(cfg)
        self.assertEqual(n.preparer(self.inv, "boot", self.secours)[0], [n.REBOOT, attendu])
