"""Construire un paquet local de test, sans installation ni privilèges."""
from pathlib import Path
import shutil
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parent
CONTROLE = """Package: the-de-session
Version: 0~essai1
Section: x11
Priority: optional
Architecture: all
Maintainer: The DE <the-de@localhost.invalid>
Depends: python3, python3-gi, gir1.2-gtk-3.0, librsvg2-common, x11-utils, x11-xserver-utils,
 xfce4-session, xfdesktop4, xfce4-panel, xfce4-settings, xfce4-appfinder,
 xfwm4, xfce4-terminal, thunar, mousepad, picom (>= 10), pulseaudio-utils,
 xfce4-notifyd, xfce4-power-manager, xfce4-screensaver, dbus-x11 | dbus-user-session
Recommends: network-manager-gnome, blueman
Description: Experimental X11 session for The DE
 Xfce with a separate user configuration, Picom and a device monitor.
"""


def construire():
    with tempfile.TemporaryDirectory() as temporaire:
        base = Path(temporaire)
        base.chmod(0o755)
        (base / "DEBIAN").mkdir()
        (base / "DEBIAN/control").write_text(CONTROLE)

        def copier(src, dest):
            fichier = base / dest
            fichier.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / src, fichier)
            fichier.chmod(0o644)

        copier("the-de.desktop", "usr/share/xsessions/the-de.desktop")
        copier("LICENSE", "usr/share/doc/the-de-session/copyright")
        for nom in ("session.py", "profil.py", "paysage.py", "sondes.py", "peripheriques.py",
                    "picom.conf", "picom-10.conf", "gtk.css"):
            copier(nom, "usr/share/the-de/" + nom)
        for icone in (ROOT / "icones").glob("*.svg"):
            copier(icone, "usr/share/the-de/icones/" + icone.name)
        for dossier in base.rglob("*"):
            if dossier.is_dir():
                dossier.chmod(0o755)
        (base / "DEBIAN/control").chmod(0o644)
        subprocess.run(["dpkg-deb", "--root-owner-group", "--build", str(base),
                        "the-de-session_essai_all.deb"], check=True)


if __name__ == "__main__":
    construire()
