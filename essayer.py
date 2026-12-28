#!/usr/bin/python3
"""The DE • ouvrir un bureau d'essai dans Xephyr sans reconfigurer le bureau hôte."""
import argparse
import os
from pathlib import Path
import re
import secrets
import select
import shutil
import signal
import subprocess as sp
import sys
import tempfile
import time

from profil import ROOT, prepare


def taille(valeur):
    m = re.fullmatch(r"(\d{3,4})x(\d{3,4})", valeur)
    if not m or not (900 <= int(m[1]) <= 4096 and 540 <= int(m[2]) <= 2400):
        raise argparse.ArgumentTypeError("Taille attendue entre 900x540 et 4096x2400")
    return int(m[1]), int(m[2])


def dimensions():
    info = sp.check_output(["xdpyinfo"], text=True, env=dict(os.environ, LC_ALL="C"))
    m = re.search(r"dimensions:\s+(\d+)x(\d+)", info)
    if not m:
        return 1120, 660
    return max(900, min(int(m[1])-80, 1440)), max(540, min(int(m[2])-135, 900))


def verifier():
    if not os.environ.get("DISPLAY"):
        sys.exit("Lance cet essai depuis une session X11.")
    outils = ["Xephyr", "xdpyinfo", "xauth", "dbus-daemon", "xfdesktop", "xfwm4",
              "xfsettingsd", "xfce4-panel", "xfce4-terminal", "xfce4-appfinder",
              "xfce4-appearance-settings", "xfce4-settings-manager", "mousepad", "picom"]
    if not shutil.which("odysseus"):
        outils.append("thunar")
    manque = [c for c in outils if not shutil.which(c)]
    if manque:
        sys.exit("Commandes manquantes (voir README) — " + ", ".join(manque))
    try:
        import gi
        gi.require_version("Gtk", "3.0")
        gi.require_version("GdkPixbuf", "2.0")
        gi.require_version("Wnck", "3.0")
        gi.require_version("Vte", "2.91")
    except (ImportError, ValueError):
        sys.exit("Installer python3-gi, gir1.2-gtk-3.0, gir1.2-wnck-3.0 et gir1.2-vte-2.91. Utilise /usr/bin/python3.")
    version = sp.check_output(["picom", "--version"], text=True).strip()
    m = re.search(r"\d+", version)
    if not m or int(m[0]) < 10:
        sys.exit(f"Picom 10 minimum, version détectée {version}")
    print("Picom", version, flush=True)
    return int(m[0])


def session(home, runtime, w, h, version, args):
    journal = home / ".cache/session.log"
    print(f"Dossier de cet essai — {home}\nJournal — {journal}", flush=True)
    env = {k:v for k,v in os.environ.items() if not k.startswith(
        ("THE_DE_", "XDG_", "DBUS_", "GTK_", "GDK_", "XFCE_", "WAYLAND_", "SESSION_MANAGER",
         "DESKTOP_", "GNOME_", "GSETTINGS_", "QT_", "XAUTHORITY", "ICEAUTHORITY"))}
    env.update(HOME=str(home), XDG_CONFIG_HOME=str(home / ".config"),
               XDG_CACHE_HOME=str(home / ".cache"), XDG_DATA_HOME=str(home / ".local/share"),
               XDG_STATE_HOME=str(home / ".local/state"), XDG_RUNTIME_DIR=str(runtime),
               XDG_CURRENT_DESKTOP="XFCE", XDG_SESSION_TYPE="x11", DESKTOP_SESSION="xfce",
               GDK_BACKEND="x11", GSETTINGS_BACKEND="memory", THE_DE_XEPHYR="1",
               XAUTHORITY=str(runtime / "Xauthority"))
    if os.environ.get("XDG_RUNTIME_DIR") and not os.environ.get("PULSE_SERVER"):
        env["THE_DE_AUDIO"] = "unix:" + os.environ["XDG_RUNTIME_DIR"] + "/pulse/native"
    cookie = secrets.token_hex(16)

    def autoriser(display):
        # xauth ne reçoit pas le secret sur la ligne de commande.
        sp.run(["xauth", "-f", env["XAUTHORITY"], "source", "-"],
               input=f"add {display} MIT-MAGIC-COOKIE-1 {cookie}\n",
               text=True, check=True, env=env)

    Path(env["XAUTHORITY"]).touch(mode=0o600)
    autoriser(":0")
    enfants = []
    with journal.open("w") as log:
        def lancer(*cmd, hote=False, **kwargs):
            proc = sp.Popen(cmd, cwd=home, env=None if hote else env, stderr=log,
                            stdout=kwargs.pop("stdout", log), start_new_session=True, **kwargs)
            enfants.append(proc)
            return proc

        try:
            # Xephyr seul utilise l'affichage hôte. Il choisit un numéro d'écran libre.
            r, s = os.pipe()
            try:
                serveur = lancer("Xephyr", "-title", "The DE - Xfce / X11",
                                  "-displayfd", str(s), "-screen", f"{w}x{h}",
                                  "-auth", env["XAUTHORITY"], "-nolisten", "tcp", "-noreset",
                                  hote=True, pass_fds=(s,))
                os.close(s)
                s = None
                if not select.select([r], [], [], 12)[0]:
                    raise RuntimeError("Démarrage de Xephyr trop long")
                num = os.read(r, 32).strip()
                if not num.isdigit():
                    raise RuntimeError("Xephyr n'a pas démarré")
            finally:
                os.close(r)
                if s is not None:
                    os.close(s)
            env["DISPLAY"] = ":" + num.decode()
            autoriser(env["DISPLAY"])
            print("Écran imbriqué", env["DISPLAY"], flush=True)
            bus = lancer("dbus-daemon", "--session", "--nofork", "--print-address=1", stdout=sp.PIPE)
            adresse = bus.stdout.readline().strip().decode()
            if not adresse:
                raise RuntimeError("Bus D-Bus de l'essai indisponible")
            env["DBUS_SESSION_BUS_ADDRESS"] = adresse

            conf = (ROOT / ("picom.conf" if version >= 12 else "picom-10.conf")).read_text()
            # Xephyr peut oublier un rectangle rafraîchi derrière le panneau flouté.
            conf = conf.replace("use-damage = true", "use-damage = false")
            if args.sans_flou:
                conf = conf.replace("blur-background = true", "blur-background = false")
                conf = conf.replace('blur-method = "gaussian"', 'blur-method = "none"')
            fichier = runtime / "picom.conf"
            fichier.write_text(conf)
            wm = lancer("xfwm4", "--compositor=off")
            settings = lancer("xfsettingsd", "--no-daemon")
            picom = lancer("picom", "--config", str(fichier))
            time.sleep(.6)
            bureau = lancer("xfdesktop")
            panneau = lancer("xfce4-panel", "--disable-wm-check")
            if args.outil:
                time.sleep(1.0)
                outil = args.outil + ".py"
                lancer("/usr/bin/python3", str(home / ".local/share/the-de" / outil))
            print("Ferme la fenêtre Xephyr ou tape Ctrl+C dans le terminal pour quitter.", flush=True)
            while serveur.poll() is None:
                for p in (bus, wm, settings, picom, bureau, panneau):
                    if p.poll() is not None:
                        time.sleep(.15)
                        if serveur.poll() is None:
                            raise RuntimeError(f"{p.args[0]} s'est arrêté (voir {journal})")
                time.sleep(.25)
        finally:
            # Ne viser que les groupes créés ici, jamais le bureau principal.
            for p in reversed(enfants):
                if p.poll() is None:
                    try:
                        os.killpg(p.pid, signal.SIGTERM)
                    except ProcessLookupError:
                        pass
            for p in enfants:
                try:
                    p.wait(timeout=2)
                except sp.TimeoutExpired:
                    p.kill()
                    p.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--taille", type=taille, metavar="1280x720")
    parser.add_argument("--active", action="store_true", help="Essayer la version choisie avec versions.py")
    ouvrir = parser.add_mutually_exclusive_group()
    for nom, action in (("peripheriques", "le suivi du matériel"), ("mire", "la mire de flou"),
                        ("ensemble", "la vue d’ensemble"), ("themes", "les thèmes du bureau"),
                        ("terminal", "le terminal"), ("noyaux", "le gestionnaire de noyaux en simulation")):
        ouvrir.add_argument("--" + nom, dest="outil", action="store_const",
                            const="apparence" if nom == "themes" else nom, help="Ouvrir " + action)
    parser.add_argument("--sans-flou", action="store_true", help="Conserver la transparence seule")
    args = parser.parse_args()
    if args.active:
        from versions import prochaine
        choix = prochaine(False, ROOT)
        print("Version essayée", choix, flush=True)
        if choix != ROOT:
            os.execv("/usr/bin/python3", ["/usr/bin/python3", str(choix / "essayer.py"),
                                         *(x for x in sys.argv[1:] if x != "--active")])
    for sig in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, signal.default_int_handler)
    version = verifier()
    w, h = args.taille or dimensions()
    base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "the-de/essais"
    base.mkdir(parents=True, exist_ok=True)
    home = Path(tempfile.mkdtemp(prefix="xfce-", dir=base)).resolve()
    for folder in ("Documents", "Images", "Bureau", ".local/share", ".cache"):
        (home / folder).mkdir(parents=True)
    prepare(home, w, h)
    # Seuls le cookie X11, le fichier Picom et les sockets sont éphémères.
    with tempfile.TemporaryDirectory(prefix="the-de-") as tmp:
        session(home, Path(tmp), w, h, version, args)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except (OSError, RuntimeError, sp.CalledProcessError) as err:
        sys.exit(str(err))
