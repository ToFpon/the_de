"""Tests sans écran. /usr/bin/python3 -m unittest -v test_profil"""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

from profil import prepare
from versions import MODULES


class SessionTest(unittest.TestCase):
    def test_bureau(self):
        for fm in ("odysseus", "thunar"):
            with self.subTest(fm=fm), tempfile.TemporaryDirectory() as dossier:
                home = Path(dossier) / "essai avec espaces"
                with patch("profil.shutil.which", return_value="odysseus" if fm == "odysseus" else None):
                    prepare(home, 1280, 720)
                cfg = home / ".config"
                conf = cfg / "xfce4/xfconf/xfce-perchannel-xml"
                panel = ET.parse(conf / "xfce4-panel.xml")
                ids = panel.findall(".//property[@name='plugin-ids']/value")
                self.assertEqual(len(ids), 17)
                for ident in ids:
                    plugin = panel.find(f".//property[@name='plugin-{ident.get('value')}']")
                    self.assertIsNotNone(plugin)
                self.assertTrue((home / "Bureau").is_dir())
                self.assertIn("$HOME/Bureau", (cfg / "user-dirs.dirs").read_text())
                bureau = ET.parse(conf / "xfce4-desktop.xml")
                self.assertEqual(bureau.find(".//property[@name='style']").get("value"), "2")
                clavier = ET.parse(conf / "xfce4-keyboard-shortcuts.xml")
                for touche in ("<Super>space", "<Super>d", "<Primary><Alt>t"):
                    self.assertIsNotNone(clavier.find(f".//property[@name='{touche}']"))
                for module in MODULES:
                    self.assertTrue((home / ".local/share/the-de" / module).is_file())
                wm = ET.parse(conf / "xfwm4.xml")
                self.assertEqual(wm.find(".//property[@name='use_compositing']").get("value"), "false")
                ET.parse(home / ".local/share/the-de/Nocturne.svg")
                for launcher in (cfg / "xfce4/panel").glob("launcher-*"):
                    ET.parse(launcher / "icone.svg")
                raccourci = cfg / "xfce4/panel/launcher-12/the-de-12.desktop"
                self.assertIn(f"Exec={fm}\n", raccourci.read_text())
                prefs = cfg / "odysseus/settings.json"
                if fm == "odysseus":
                    self.assertLessEqual(json.loads(prefs.read_text())["window_height"], 720-154)
                else:
                    self.assertFalse(prefs.exists())
