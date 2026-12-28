"""Profil persistant et écran principal, sans ouvrir de session."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
import xml.etree.ElementTree as ET

import session


XRANDR = """Screen 0: minimum 16 x 16, current 3200 x 1080, maximum 8192 x 8192
eDP-1 connected 1280x720+0+0 (normal left inverted right x axis y axis)
DP-1 connected primary 1920x1080+1280+0 (normal left inverted right x axis y axis)
HDMI-1 disconnected (normal left inverted right x axis y axis)
"""


class SessionNativeTest(unittest.TestCase):
    def test_ecran_principal(self):
        self.assertEqual(session.moniteurs(XRANDR),
                         ((1920, 1080, 1280, 0), ["eDP-1", "DP-1"]))
        self.assertEqual(session.moniteurs(XRANDR.replace("primary", ""))[0],
                         (1280, 720, 0, 0))
        with self.assertRaises(RuntimeError):
            session.moniteurs("HDMI-1 disconnected")

    @patch("session.subprocess.check_output", return_value=XRANDR)
    def test_premier_demarrage_et_personnalisation(self, commande):
        with tempfile.TemporaryDirectory() as dossier:
            racine = Path(dossier) / "profil avec espaces"
            cfg = racine / "the-de/x11"
            ancien = racine / "xfce4"
            ancien.mkdir(parents=True)
            (ancien / "memo").write_text("à conserver")
            (racine / "user-dirs.dirs").write_text('XDG_DESKTOP_DIR="$HOME/Mon Bureau"')
            session.initialiser(cfg)
            self.assertEqual((cfg / "user-dirs.dirs").read_text(), (racine / "user-dirs.dirs").read_text())
            conf = cfg / "xfce4/xfconf/xfce-perchannel-xml"
            bureau = ET.parse(conf / "xfce4-desktop.xml")
            fond = bureau.find(".//property[@name='monitorDP-1']//property[@name='last-image']")
            self.assertEqual(Path(fond.get("value")), cfg / "Nocturne.svg")
            self.assertTrue((cfg / "Nocturne.svg").exists())
            panneau = ET.parse(conf / "xfce4-panel.xml")
            self.assertEqual(panneau.find(".//property[@name='position']").get("value"),
                             "p=9;x=2240;y=31")
            logout = cfg / "xfce4/panel/launcher-17/the-de-17.desktop"
            self.assertIn("Exec=xfce4-session-logout", logout.read_text())
            self.assertFalse((cfg / "odysseus").exists())
            self.assertIn("--compositor=off", (conf / "xfce4-session.xml").read_text())
            (cfg / "gtk-3.0/gtk.css").write_text("mes couleurs")
            session.initialiser(cfg)
            self.assertEqual((cfg / "gtk-3.0/gtk.css").read_text(), "mes couleurs")
            self.assertEqual((ancien / "memo").read_text(), "à conserver")
            commande.assert_called_once()

    @patch("session.subprocess.check_output", return_value=XRANDR)
    @patch("session.prepare", side_effect=OSError("interruption"))
    def test_creation_interrompue(self, preparer, commande):
        with tempfile.TemporaryDirectory() as dossier:
            cfg = Path(dossier) / "the-de/x11"
            with self.assertRaises(OSError):
                session.initialiser(cfg)
            self.assertFalse(cfg.exists())
            self.assertEqual(list(cfg.parent.iterdir()), [])

    @patch("session.subprocess.run", return_value=Mock(stdout=b"window id # 0x11"))
    @patch("session.picom", return_value=["picom"])
    @patch("session.subprocess.Popen")
    def test_arret_du_compositeur(self, lancer, commande, xprop):
        effet, bureau = Mock(), Mock()
        effet.poll.return_value = None
        bureau.wait.return_value = 0
        bureau.poll.side_effect = [None, 0]
        lancer.side_effect = [bureau, effet]
        self.assertEqual(session.session_x11(), 0)
        effet.terminate.assert_called_once()
        effet.wait.assert_called_once()
        bureau.terminate.assert_not_called()

    @patch("session.picom", return_value=["picom"])
    @patch("session.subprocess.Popen")
    def test_echec_du_bureau(self, lancer, commande):
        effet = Mock()
        effet.poll.return_value = None
        lancer.side_effect = [FileNotFoundError(), effet]
        with self.assertRaises(FileNotFoundError):
            session.session_x11()
        lancer.assert_called_once_with(["startxfce4"])
        effet.terminate.assert_not_called()

    def test_refus_hors_connexion(self):
        for env in ({}, {"DISPLAY": ":1", "XDG_SESSION_TYPE": "wayland"},
                    {"DISPLAY": ":1", "XDG_SESSION_TYPE": "x11", "SESSION_MANAGER": "en cours"}):
            with self.subTest(env=env), patch.dict(os.environ, env, clear=True):
                with self.assertRaises(SystemExit):
                    session.ouvrir()
