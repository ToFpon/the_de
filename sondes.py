"""Lectures indépendantes pour la fenêtre Périphériques. Aucune action sur le matériel."""
from dataclasses import dataclass
import logging
import os
from pathlib import Path
import re
import subprocess
import threading

from gi.repository import Gio, GLib


@dataclass(frozen=True)
class Etat:
    titre: str
    detail: str
    couleur: str = "actif"


def indisponible(detail):
    return Etat("Indisponible", detail, "attente")


def lire(service, chemin, interface, methode, args=None):
    bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
    reponse = bus.call_sync(service, chemin, interface, methode, args, None,
                            Gio.DBusCallFlags.NO_AUTO_START, 1500, None)
    return reponse.unpack()[0]


def proprietes(service, chemin, interface):
    return lire(service, chemin, "org.freedesktop.DBus.Properties", "GetAll",
                GLib.Variant("(s)", (interface,)))


def reseau():
    nm = "org.freedesktop.NetworkManager"
    valeurs = proprietes(nm, "/org/freedesktop/NetworkManager", nm)
    etat = valeurs["State"]
    titre = {10: "Réseau désactivé", 20: "Déconnecté", 30: "Déconnexion",
             40: "Connexion en cours", 50: "Réseau local", 60: "Accès limité",
             70: "Connecté"}.get(etat, "État inconnu")
    type_lien = valeurs.get("PrimaryConnectionType", "")
    detail = {"802-11-wireless": "Wi-Fi", "802-3-ethernet": "Ethernet",
              "gsm": "Réseau mobile", "vpn": "VPN"}.get(type_lien, type_lien)
    return Etat(titre, detail or "NetworkManager", "actif" if etat >= 50 else "repos")


def energie():
    up = "org.freedesktop.UPower"
    info = proprietes(up, "/org/freedesktop/UPower/devices/DisplayDevice", up + ".Device")
    if not info.get("IsPresent"):
        return Etat("Sans batterie", "Aucune batterie détectée", "repos")
    etat = {1: "En charge", 2: "En décharge", 3: "Vide", 4: "Charge complète",
            5: "Charge en attente", 6: "Décharge en attente"}.get(info["State"], "UPower")
    return Etat(f"{info['Percentage']:.0f} %", etat)


def bluetooth():
    objets = lire("org.bluez", "/", "org.freedesktop.DBus.ObjectManager", "GetManagedObjects")
    adaptateurs = [obj["org.bluez.Adapter1"] for obj in objets.values() if "org.bluez.Adapter1" in obj]
    if not adaptateurs:
        return Etat("Aucun adaptateur", "BlueZ", "repos")
    if not any(a.get("Powered") for a in adaptateurs):
        return Etat("Désactivé", "Radio éteinte", "repos")
    actifs = [obj["org.bluez.Device1"].get("Alias") or "Appareil"
              for obj in objets.values() if obj.get("org.bluez.Device1", {}).get("Connected")]
    return Etat("Activé", " · ".join(actifs) or "Aucun appareil connecté")


def montages(lignes):
    # Lire la table du noyau, jamais le contenu ni l'espace libre d'un NAS.
    locaux, distants = set(), set()
    for ligne in lignes:
        gauche, sep, droite = ligne.partition(" - ")
        champs = gauche.split()
        infos = droite.split()
        if not sep or len(champs) < 5 or len(infos) < 2:
            continue
        fs, source = infos[:2]
        if fs in {"nfs", "nfs4", "cifs", "smb3", "fuse.sshfs", "davfs", "fuse.davfs"}:
            distants.add(champs[4])
        elif source.startswith("/dev/") and not source.startswith("/dev/loop"):
            locaux.add(champs[2])
    return len(locaux), len(distants)


def stockage():
    with Path("/proc/self/mountinfo").open(errors="replace") as table:
        locaux, distants = montages(table)
    return Etat(f"{locaux} volume{'s' if locaux > 1 else ''} sur disque",
                f"{distants} montage{'s' if distants > 1 else ''} réseau",
                "actif" if locaux or distants else "repos")


def commande(*args):
    return subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          stdin=subprocess.DEVNULL, env=dict(os.environ, LC_ALL="C.UTF-8", LANGUAGE="C"),
                          encoding="utf-8", errors="replace", timeout=1.5, check=True).stdout


def ecrans():
    modes = commande("xrandr", "--listactivemonitors").splitlines()[1:]
    noms = [ligne.split()[-1] for ligne in modes if ligne.strip()]
    if noms == ["default"] and os.environ.get("THE_DE_XEPHYR") == "1":
        noms = ["Écran virtuel Xephyr"]
    return Etat(f"{len(noms)} écran{'s' if len(noms) > 1 else ''}", " · ".join(noms) or "X11")


def audio():
    # Xephyr utilise un XDG_RUNTIME_DIR privé. Seul pactl consulte le socket audio.
    serveur = os.environ.get("THE_DE_AUDIO")
    args = ["--server", serveur] if serveur else []
    # pactl 17 peut remplacer un nom accentué par "(null)" dans le JSON,
    # même en UTF-8. La sortie texte conserve le nom et l'état en une lecture.
    texte = commande("pactl", *args, "list", "sinks")
    if not texte.strip():
        return Etat("Aucune sortie", "PulseAudio ou PipeWire", "repos")
    sorties, actives = [], []
    for bloc in re.split(r"(?m)(?=^Sink #\d+)", texte.strip()):
        if not bloc:
            continue
        entete, *lignes = bloc.splitlines()
        champs = {}
        for ligne in lignes:
            cle, _, valeur = ligne.partition(":")
            if cle.strip() in ("State", "Description"):
                champs[cle.strip()] = valeur.strip()
        if not entete.startswith("Sink #") or "State" not in champs:
            return indisponible("Format de sortie de pactl")
        nom = champs.get("Description", "")
        if not nom or nom == "(null)":
            nom = "Sortie " + entete.removeprefix("Sink #").strip()
        sorties.append(nom)
        if champs["State"] == "RUNNING":
            actives.append(nom)
    return Etat("Lecture en cours" if actives else "Au repos",
                " · ".join(actives or sorties), "actif" if actives else "repos")


SONDES = (
    ("Réseau", "network-wireless-symbolic", reseau, "NetworkManager"),
    ("Stockage", "drive-harddisk-symbolic", stockage, "Table des montages"),
    ("Son", "audio-volume-high-symbolic", audio, "Serveur audio ou pactl"),
    ("Bluetooth", "bluetooth-active-symbolic", bluetooth, "BlueZ"),
    ("Énergie", "battery-good-symbolic", energie, "UPower"),
    ("Affichage", "video-display-symbolic", ecrans, "XRandR"),
)


class Sonde:
    """Une seule lecture à la fois, même si le noyau retient le fil de travail."""

    def __init__(self, lire_etat, source, afficher, delai=2400):
        self.lire = lire_etat
        self.source = source
        self.afficher = afficher
        self.delai = delai
        self.occupee = False
        self.minuteur = 0

    def lancer(self):
        if self.occupee:
            return
        self.occupee = True
        self.minuteur = GLib.timeout_add(self.delai, self.expirer)
        threading.Thread(target=self._travail, daemon=True).start()

    def expirer(self):
        self.minuteur = 0
        self.afficher(Etat("Délai dépassé", self.source, "attente"))
        return GLib.SOURCE_REMOVE

    def _travail(self):
        try:
            resultat = self.lire()
        except subprocess.TimeoutExpired:
            resultat = Etat("Délai dépassé", self.source, "attente")
        except GLib.Error as err:
            if err.matches(Gio.io_error_quark(), Gio.IOErrorEnum.TIMED_OUT):
                resultat = Etat("Délai dépassé", self.source, "attente")
            else:
                resultat = indisponible(self.source)
        except (OSError, subprocess.SubprocessError, ValueError, KeyError):
            resultat = indisponible(self.source)
        except Exception:
            logging.exception("Lecture impossible pour %s", self.source)
            resultat = indisponible(self.source)
        GLib.idle_add(self._fin, resultat)

    def _fin(self, resultat):
        self.occupee = False
        if self.minuteur:
            GLib.source_remove(self.minuteur)
            self.minuteur = 0
            self.afficher(resultat)
        return GLib.SOURCE_REMOVE
