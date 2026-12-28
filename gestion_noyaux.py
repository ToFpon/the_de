"""Noyaux Debian/Ubuntu. Collecte et simulation sans privilèges, commandes sans shell."""
from dataclasses import dataclass
import os
from pathlib import Path
import re
import subprocess

IMAGE = re.compile(r"linux-image-(?:unsigned-)?([0-9]+\.[0-9]+\.[0-9]+[a-z0-9+.-]*-[a-z0-9+.-]+)")
APT = "/usr/bin/apt-get"
REBOOT = "/usr/sbin/grub-reboot"
DEMO = os.environ.get("THE_DE_XEPHYR") == "1"
ACTIF = os.uname().release
NATIVE = (not DEMO and os.environ.get("DESKTOP_SESSION") == "the-de"
          and Path(__file__).resolve().parent == Path(os.environ.get("THE_DE_SESSION_DIR") or "/usr/share/the-de"))


def lire(*commande, delai=15):
    resultat = subprocess.run(commande, capture_output=True, text=True, errors="replace", timeout=delai,
                              env=dict(os.environ, LC_ALL="C", LANGUAGE="C"))
    if resultat.returncode:
        raise RuntimeError(resultat.stderr.strip()[:600] or "La commande a échoué.")
    return resultat.stdout


def version(paquet):
    image = IMAGE.fullmatch(paquet)
    if not image or paquet.endswith(("-dbg", "-dbgsym")):
        raise ValueError("Il faut une image de noyau versionnée.")
    return image[1]


def cle(paquet):
    return [(1, int(x)) if x.isdigit() else (0, x) for x in re.split(r"(\d+)", version(paquet))]


def images(noms):
    return {p for p in noms if IMAGE.fullmatch(p) and not p.endswith(("-dbg", "-dbgsym"))}


def menu_grub(texte):
    """Identifiants GRUB stables du sous-menu Linux de ce système, hors récupération."""
    if not re.search(r"(?m)^\s*save_env\s+next_entry\s*$", texte):
        return {}
    racines = re.findall(r"(?m)^menuentry .*?'gnulinux-simple-([a-zA-Z0-9.+_-]+)'\s*\{", texte)
    if len(racines) != 1:
        return {}
    racine = racines[0]
    parent = "gnulinux-advanced-" + racine
    entree = re.compile(r"^\s+menuentry .*?'(gnulinux-([a-zA-Z0-9.+_-]+)-advanced-" +
                        re.escape(racine) + r")'\s*\{")
    menu = False
    resultats = {}
    for ligne in texte.splitlines():
        if ligne.startswith("submenu "):
            menu = ("'" + parent + "'") in ligne
        elif ligne.startswith("}"):
            menu = False
        elif menu and (m := entree.match(ligne)):
            resultats.setdefault(m[2], []).append(parent + ">" + m[1])
    return {k: v[0] for k, v in resultats.items() if len(v) == 1}


def grub():
    # GRUB doit pouvoir effacer next_entry lui-même au démarrage.
    env = Path("/boot/grub/grubenv")
    try:
        if not Path(REBOOT).is_file() or env.is_symlink() or env.stat().st_size != 1024:
            return {}
        typ, numero = lire("/usr/bin/findmnt", "-n", "-o", "FSTYPE,MAJ:MIN", "-T", str(env)).split()
        disque = (Path("/sys/dev/block") / numero).resolve(strict=True)
        if typ not in ("ext2", "ext3", "ext4") or "/virtual/" in str(disque):
            return {}
        return menu_grub(env.with_name("grub.cfg").read_text(errors="replace"))
    except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired):
        return {}


@dataclass
class Inventaire:
    installes: set
    catalogue: set
    complets: set
    entrees: dict
    actif: str
    exemple: bool = False
    remarque: str = ""

    def retirer(self, paquet):
        return (paquet in self.installes and version(paquet) != self.actif
                and self.actif in self.complets and bool(self.complets - {self.actif, version(paquet)}))


def inventaire():
    try:
        liste = lire("/usr/bin/dpkg-query", "-W", "-f=${Package} ${db:Status-Status}\n")
    except OSError:
        if not DEMO:
            raise
        liste = ""
    installes = images(ligne.split()[0] for ligne in liste.splitlines() if ligne.endswith(" installed"))
    remarque = ""
    try:
        catalogue = set(lire("/usr/bin/apt-cache", "pkgnames").splitlines())
    except (OSError, RuntimeError, subprocess.TimeoutExpired):
        catalogue = set()
        remarque = "Catalogue APT indisponible."
    dispo = images(p for p in catalogue if not p.startswith("linux-image-unsigned-"))
    if DEMO and not installes and not dispo:
        # Conteneur de démonstration dépourvu de catalogue et de tout paquet noyau.
        noms = ["6.8.0-" + n + "-generic" for n in ("53", "52", "51", "50")]
        paquets = ["linux-image-" + v for v in noms]
        return Inventaire(set(paquets[1:]), set(paquets), set(noms[1:]),
                          {v: "exemple" for v in noms[1:]}, noms[1], exemple=True)
    complets = {v for v in map(version, installes)
                if Path("/boot/vmlinuz-" + v).is_file() and Path("/boot/initrd.img-" + v).is_file()
                and Path("/lib/modules", v).is_dir()}
    if not dispo:
        remarque = "Aucune image proposée par le cache APT local."
    return Inventaire(installes, dispo, complets, grub(), ACTIF, remarque=remarque)


def controler(rapport, action, paquet):
    retraits, ajouts = [], []
    for ligne in rapport.splitlines():
        champs = ligne.split()
        if len(champs) >= 2:
            nom = champs[1].split(":")[0]
            if champs[0] in ("Remv", "Purg"):
                retraits.append(nom)
            elif champs[0] == "Inst":
                ajouts.append(nom)
    if action == "remove":
        if retraits != [paquet] or ajouts:
            raise ValueError("APT prévoit d’autres changements. Retrait refusé pour préserver les dépendances.")
    elif retraits or paquet not in ajouts:
        raise ValueError("APT ne peut pas installer cette image et ses dépendances sans retrait.")


def preparer(inv, action, paquet):
    v = version(paquet)
    if action == "boot":
        if paquet not in inv.installes or v not in inv.complets or v not in inv.entrees:
            raise ValueError("Aucune entrée GRUB vérifiée pour ce noyau.")
        return [REBOOT, inv.entrees[v]], (
            "Le prochain démarrage demandera Linux " + v + ". Aucun redémarrage automatique.\n"
            "GRUB doit pouvoir effacer son choix après lecture. Sinon ce choix peut persister. "
            "Pour revenir au noyau précédent, utilise les options avancées du menu GRUB.")
    if action == "remove":
        if not inv.retirer(paquet):
            raise ValueError("Conserve le noyau actif et au moins un noyau de secours complet.")
        # dpkg ne peut retirer que le paquet nommé. Aucune suppression en cascade.
        cmd = ["/usr/bin/dpkg", "--remove", paquet]
    elif action == "install" and paquet in inv.catalogue - inv.installes and not paquet.startswith("linux-image-unsigned-"):
        cmd = [APT, "--no-remove", "install", paquet]
    else:
        raise ValueError("Action non disponible pour ce noyau.")
    if inv.exemple:
        return cmd, "Données fictives. Aucune commande ne sera exécutée."
    rapport = lire(APT, "--simulate", action, paquet, delai=40)
    controler(rapport, action, paquet)
    return cmd, rapport


def executer(action, paquet, proposition):
    if not NATIVE or not Path("/usr/bin/sudo").is_file():
        raise ValueError("Les changements système nécessitent la session The DE installée et sudo.")
    # Revalider après le dialogue. Ne jamais transmettre un texte saisi à un shell.
    cmd, rapport = preparer(inventaire(), action, paquet)
    if (cmd, rapport) != proposition:
        raise ValueError("Le système a changé entre-temps. Actualise la liste.")
    return subprocess.Popen(["/usr/bin/xfce4-terminal", "--disable-server", "--hold",
                             "--execute", "/usr/bin/sudo", "--", *cmd])
