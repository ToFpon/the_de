"""Les mises à jour ne visent que l'arborescence temporaire du test."""
import json
import os
import signal
import subprocess
import sys
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import versions as v


class BasculeTest(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        base = Path(dossier.name)
        env = patch.dict(os.environ, XDG_DATA_HOME=str(base))
        env.start()
        self.addCleanup(env.stop)
        self.magasin = v.depot(False)
        self.active = v.empreinte(v.RACINE)
        v.choisir(self.magasin, v.RACINE)
        self.source = base / "nouveau bureau"
        (self.source / "icones").mkdir(parents=True)
        for nom in v.FICHIERS:
            (self.source / nom).write_bytes((v.RACINE / nom).read_bytes())
        with (self.source / "gtk.css").open("a") as f:
            f.write("\n/* nouveau profil */\n")
        self.nouvelle = v.empreinte(self.source)

    def test_retour_et_reinstallation(self):
        with self.assertRaises(ValueError):
            v.choisir(self.magasin)
        origine = v.prochaine(False, None)
        v.choisir(self.magasin, self.source)
        v.choisir(self.magasin, self.source)
        self.assertEqual(v.etat(self.magasin), (self.nouvelle, self.active))
        self.assertEqual(v.empreinte(origine), self.active)
        self.assertEqual(v.prochaine(False, None), self.magasin/self.nouvelle)
        v.choisir(self.magasin)
        self.assertEqual(v.etat(self.magasin), (self.active, self.nouvelle))
        self.assertEqual(v.prochaine(False, None), origine)
        self.assertEqual(v.etat(v.depot(True)), (None, None))

    def test_premiere_session_conserve_le_paquet(self):
        v.choisir(v.depot(True), self.source, v.RACINE)
        self.assertEqual(v.etat(v.depot(True)), (self.nouvelle, self.active))
        self.assertEqual(v.etat(self.magasin), (self.active, None))

    def test_interruption_avant_bascule(self):
        def panne(src, dest):
            self.assertEqual(v.prochaine(False, None), self.magasin/self.active)
            self.assertEqual(v.empreinte(self.magasin/self.nouvelle), self.nouvelle)
            raise OSError("Disque plein")
        with patch("versions.os.replace", side_effect=panne), self.assertRaises(OSError):
            v.choisir(self.magasin, self.source)
        self.assertEqual(v.etat(self.magasin), (self.active, None))
        v.choisir(self.magasin, self.source)
        self.assertEqual(v.etat(self.magasin), (self.nouvelle, self.active))

    def test_processus_tue_pendant_publication(self):
        # Couper uniquement le processus du test, au dernier instant avant os.replace.
        programme = """
import os, signal, sys
from pathlib import Path
import versions as v
def interrompre(src, dest):
    os.kill(os.getpid(), signal.SIGKILL)
v.os.replace = interrompre
v.choisir(v.depot(False), Path(sys.argv[1]))
"""
        essai = subprocess.run([sys.executable, "-c", programme, str(self.source)], cwd=v.RACINE, timeout=15)
        self.assertEqual(essai.returncode, -signal.SIGKILL)
        self.assertEqual(v.prochaine(False, None), self.magasin/self.active)
        self.assertEqual(v.empreinte(self.magasin/self.nouvelle), self.nouvelle)

    def test_ajout_module_et_retour_entre_deux_inventaires(self):
        chemin = self.source / "contenu.json"
        inventaire = json.loads(chemin.read_text())
        inventaire["modules"].append("outils.py")
        chemin.write_text(json.dumps(inventaire))
        (self.source / "outils.py").write_text("valeur = 3")
        v.choisir(self.magasin, self.source)
        self.assertTrue((v.prochaine(False, None)/"outils.py").is_file())
        v.choisir(self.magasin)
        self.assertEqual(v.prochaine(False, None), self.magasin/self.active)

    def test_modification_pendant_la_question(self):
        ancienne = v.etat(self.magasin)
        with self.assertRaises(ValueError):
            v.choisir(self.magasin, self.source, empreinte_attendue=self.active)
        self.assertEqual(v.etat(self.magasin), ancienne)
        v.choisir(self.magasin, self.source)
        with self.assertRaises(ValueError):
            v.choisir(self.magasin, attendus=ancienne)
        self.assertEqual(v.etat(self.magasin), (self.nouvelle, self.active))

    def test_meme_version_toute_la_session(self):
        import ouvrir
        v.choisir(v.depot(True), v.RACINE)
        with patch("ouvrir.os.execv") as lancer, patch.dict(os.environ), patch("sys.argv", ["ouvrir.py", "--connexion-x11"]):
            ouvrir.main()
            depart = v.depot(True)/self.active
            self.assertEqual(lancer.call_args.args[1][1], str(depart/"session.py"))
            v.choisir(v.depot(True), self.source)
            with patch("sys.argv", ["ouvrir.py", "terminal"]):
                ouvrir.main()
            self.assertEqual(lancer.call_args.args[1][1], str(depart/"terminal.py"))
            ouvrir.main()
            self.assertEqual(lancer.call_args.args[1][1], str(v.depot(True)/self.nouvelle/"session.py"))

    def test_partielle_ou_invalide(self):
        fichier = self.source / "session.py"
        fichier.write_text("def impossible(")
        with self.assertRaises(SyntaxError):
            v.choisir(self.magasin, self.source)
        fichier.unlink()
        with self.assertRaises(ValueError):
            v.choisir(self.magasin, self.source)
        fichier.symlink_to(v.RACINE / "session.py")
        with self.assertRaises(ValueError):
            v.choisir(self.magasin, self.source)
        self.assertEqual(v.etat(self.magasin), (self.active, None))

    def test_repli_automatique_et_choix_invalide(self):
        v.choisir(self.magasin, self.source)
        (self.magasin/self.nouvelle/"profil.py").unlink()
        self.assertEqual(v.prochaine(False, None), self.magasin/self.active)
        (self.magasin/"selection.json").write_text('["../autre", null]')
        self.assertEqual(v.prochaine(False, v.BASE), v.BASE)
