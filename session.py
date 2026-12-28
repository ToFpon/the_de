"""Point d'entrée X11 du gestionnaire de connexion. Pour un essai, utiliser essayer.py."""
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile
import time

from profil import ROOT, prepare


def moniteurs(rapport):
    """Coordonnées XRandR en pixels du principal et noms des sorties actives."""
    actifs = []
    for ligne in rapport.splitlines():
        champs = ligne.split()
        if len(champs) < 3 or champs[1] != "connected":
            continue
        match = re.search(r"\b(\d+)x(\d+)([+-]\d+)([+-]\d+)\b", ligne)
        if match:
            actifs.append((champs[2] == "primary", champs[0], tuple(map(int, match.groups()))))
    if not actifs:
        raise RuntimeError("XRandR ne signale aucun écran actif.")
    principal = max(actifs, key=lambda a: a[0])
    return principal[2], [nom for _, nom, _ in actifs]


def initialiser(config):
    if config.is_dir():
        return
    config.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    rapport = subprocess.check_output(["xrandr", "--current"], text=True, timeout=5)
    (w, h, x, y), sorties = moniteurs(rapport)
    with tempfile.TemporaryDirectory(dir=config.parent) as tmp:
        prepare(Path(tmp), w, h, config_finale=config, origine=(x, y), sorties=sorties)
        cfg = Path(tmp) / ".config"
        # Tout est prêt avant de rendre le profil visible. Ne pas fusionner avec
        # un profil existant ni écraser ses personnalisations au prochain login.
        cfg.rename(config)


def picom():
    version = subprocess.check_output(["picom", "--version"], text=True, timeout=4)
    major = re.search(r"\d+", version)
    if not major or int(major[0]) < 10:
        sys.exit("Picom 10 minimum")
    cfg = "picom.conf" if int(major[0]) >= 12 else "picom-10.conf"
    return ["picom", "--config", str(ROOT / cfg)]


def session_x11():
    # Un serveur X peut survivre à la déconnexion. Fermer uniquement les
    # processus de cette session, sans rechercher d'autres Picom par leur nom.
    enfants = []

    def quitter(sig, trame):
        raise SystemExit(128 + sig)

    signaux = (signal.SIGHUP, signal.SIGTERM, signal.SIGINT)
    anciens = {s: signal.signal(s, quitter) for s in signaux}
    try:
        commande = picom()
        bureau = subprocess.Popen(["startxfce4"])
        enfants.append(bureau)
        # Attendre le gestionnaire de fenêtres avant d'activer les effets.
        # Xfce poursuit son démarrage même si la propriété X11 est absente.
        for _ in range(30):
            if bureau.poll() is not None:
                return bureau.returncode
            try:
                resultat = subprocess.run(["xprop", "-root", "_NET_SUPPORTING_WM_CHECK"],
                                           capture_output=True, timeout=1)
            except (OSError, subprocess.TimeoutExpired):
                break
            if b"0x" in resultat.stdout:
                break
            time.sleep(.1)
        enfants.append(subprocess.Popen(commande))
        return bureau.wait()
    finally:
        for s in signaux:
            signal.signal(s, signal.SIG_IGN)
        for enfant in reversed(enfants):
            if enfant.poll() is None:
                enfant.terminate()
                try:
                    enfant.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    enfant.kill()
                    enfant.wait()
        for s, ancien in anciens.items():
            signal.signal(s, ancien)


def ouvrir():
    if (not os.environ.get("DISPLAY") or os.environ.get("XDG_SESSION_TYPE") != "x11"
            or os.environ.get("SESSION_MANAGER") or os.environ.get("WAYLAND_DISPLAY")):
        sys.exit("Choisir The DE (X11) à la connexion ou lancer essayer.py pour un essai.")
    config = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "the-de/x11"
    cache = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "the-de/x11"
    initialiser(config)
    cache.mkdir(parents=True, exist_ok=True)
    # Les entrées du menu restent propres à The DE, même si un autre Xfce est installé.
    repertoires = os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share"
    os.environ.update(XDG_DATA_DIRS="/usr/share/the-de/lanceurs:" + repertoires,
                      XDG_CONFIG_HOME=str(config), XDG_CACHE_HOME=str(cache),
                      XDG_CURRENT_DESKTOP="XFCE", XDG_MENU_PREFIX="xfce-",
                      DESKTOP_SESSION="the-de", GDK_BACKEND="x11")
    return session_x11()


if __name__ == "__main__":
    if sys.argv[1:] == ["--connexion-x11"]:
        sys.exit(ouvrir())
    else:
        sys.exit("Lancez essayer.py pour un essai ou choisissez The DE à la connexion.")
