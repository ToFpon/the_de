"""Préférences du terminal, sans ouvrir de shell."""
from pathlib import Path
import tempfile
import unittest

import profils


class ProfilsTest(unittest.TestCase):
    def test_charger_et_modifier(self):
        with tempfile.TemporaryDirectory() as d:
            chemin = Path(d) / "the-de/terminal.json"
            initial = profils.charger(chemin)
            p = profils.defauts()
            p["Indigo"] = dict(p["Forêt"], opacite=68, texte="#feffaa")
            profils.enregistrer(chemin, p, "Indigo", initial)
            self.assertEqual(profils.charger(chemin), (p, "Indigo"))
            with self.assertRaises(ValueError):
                profils.enregistrer(chemin, *initial, attendus=initial)
            self.assertEqual(profils.charger(chemin), (p, "Indigo"))
            chemin.write_text("fichier incomplet")
            self.assertEqual(profils.charger(chemin), initial)

    def test_validation(self):
        p = profils.defauts()["Nocturne"]
        self.assertTrue(profils.valide(p))
        for changement in (dict(opacite=101), dict(opacite=False), dict(fond="abc"),
                           dict(palette=["#ff0000"]*15), dict(police=None)):
            self.assertFalse(profils.valide(dict(p, **changement)))
