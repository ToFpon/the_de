"""Installation locale et transactionnelle de The DE, avec retour à la précédente."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import xml.etree.ElementTree as ET

BASE = Path("/usr/share/the-de")
RACINE = Path(__file__).resolve().parent
OUTILS = ("ensemble", "apparence", "noyaux", "peripheriques", "terminal", "mises_a_jour")
FIXES = ("essayer.py", "session.py", "profil.py", "versions.py", "ouvrir.py",
         "mire.py", "picom.conf", "picom-10.conf", "gtk.css")


def contenu(dossier):
    # Chaque version peut ajouter des modules sans invalider la précédente.
    fichier = dossier / "contenu.json"
    if fichier.is_symlink() or fichier.stat().st_size > 64_000:
        raise ValueError("Liste de fichiers invalide.")
    donnees = json.loads(fichier.read_text())
    for cle, motif in (("modules", r"[a-z][a-z0-9_]*\.py"), ("icones", r"[a-z][a-z0-9_-]*")):
        noms = donnees.get(cle) if isinstance(donnees, dict) else None
        if (not isinstance(noms, list) or not noms
                or not all(isinstance(n, str) and re.fullmatch(motif, n) for n in noms)
                or len(set(noms)) != len(noms)):
            raise ValueError("Liste de fichiers invalide.")
    modules = tuple(donnees["modules"])
    requis = {n + ".py" for n in OUTILS} | {
        "gestion_noyaux.py", "profils.py", "interface.py", "sondes.py", "paysage.py"}
    if not requis <= set(modules) or set(modules).intersection(FIXES):
        raise ValueError("Liste des outils incomplète.")
    if not {"ensemble", "iris", "terminal", "noyaux", "palette", "peripheriques", "reglages",
            "notes", "recherche", "dossiers", "activite", "session"} <= set(donnees["icones"]):
        raise ValueError("Liste des icônes incomplète.")
    return modules, (*FIXES, "contenu.json", *modules, *(f"icones/{n}.svg" for n in donnees["icones"]))


MODULES, FICHIERS = contenu(RACINE)


def depot(session):
    donnees = Path(os.environ.get("XDG_DATA_HOME") or Path.home()/".local/share")
    return donnees / "the-de/versions" / ("session" if session else "essai")


def empreinte(dossier):
    if dossier.is_symlink() or (dossier / "icones").is_symlink():
        raise ValueError("Le dossier de version doit être local et indépendant.")
    h = hashlib.sha256()
    for nom in sorted(contenu(dossier)[1]):
        chemin = dossier / nom
        if not chemin.is_file() or chemin.is_symlink() or chemin.stat().st_size > 4_000_000:
            raise ValueError(f"Fichier manquant ou invalide · {nom}")
        data = chemin.read_bytes()
        if not data:
            raise ValueError(f"Fichier vide · {nom}")
        if nom.endswith(".py"):
            compile(data, nom, "exec")
        elif nom.endswith(".svg"):
            ET.fromstring(data)
        h.update(nom.encode() + b"\0" + hashlib.sha256(data).digest())
    return h.hexdigest()


def synchroniser(dossier):
    fd = os.open(dossier, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def preparer(source, magasin):
    attendu = empreinte(source)
    final = magasin / attendu
    if not final.exists():
        with tempfile.TemporaryDirectory(dir=magasin, prefix=".preparation-") as tmp:
            racine = Path(tmp)
            (racine / "icones").mkdir()
            for nom in contenu(source)[1]:
                with (racine / nom).open("xb") as sortie:
                    sortie.write((source / nom).read_bytes())
                    sortie.flush()
                    os.fsync(sortie.fileno())
            if empreinte(racine) != attendu:
                raise ValueError("Les fichiers ont changé pendant la préparation.")
            synchroniser(racine / "icones")
            synchroniser(racine)
            racine.rename(final)
            synchroniser(magasin)
    if empreinte(final) != attendu:
        raise ValueError("Version locale endommagée.")
    return attendu


def etat(magasin):
    try:
        data = json.loads((magasin / "selection.json").read_text())
    except FileNotFoundError:
        return None, None
    if (not isinstance(data, list) or len(data) != 2 or not isinstance(data[0], str)
            or not all(isinstance(s, str) and re.fullmatch("[0-9a-f]{64}", s)
                       for s in data if s is not None)):
        raise ValueError("Sélection invalide.")
    return tuple(data)


def verifier(magasin, identifiant):
    if not identifiant or empreinte(magasin / identifiant) != identifiant:
        raise ValueError("Version absente ou incomplète.")
    return magasin / identifiant


def choisir(magasin, source=None, origine=None, *, attendus=None, empreinte_attendue=None):
    """Un seul remplacement pour publier les deux références. Aucun dossier en service n'est effacé."""
    magasin.mkdir(parents=True, mode=0o700, exist_ok=True)
    with (magasin / "verrou").open("a") as verrou:
        fcntl.flock(verrou, fcntl.LOCK_EX)
        active, ancienne = etat(magasin)
        if attendus is not None and (active, ancienne) != attendus:
            raise ValueError("La sélection a changé. Actualise les versions.")
        if source is None:
            if not ancienne:
                raise ValueError("Aucune version précédente enregistrée.")
            verifier(magasin, ancienne)
            selection = [ancienne, active]
        else:
            nouvelle = preparer(source, magasin)
            if empreinte_attendue and empreinte_attendue != nouvelle:
                raise ValueError("Le dossier sélectionné a changé. Vérifie de nouveau son contenu.")
            if nouvelle == active:
                verifier(magasin, active)
                return
            if active:
                verifier(magasin, active)
            elif origine and origine.is_dir():
                active = preparer(origine, magasin)
            selection = [nouvelle, active if active != nouvelle else None]
        with tempfile.NamedTemporaryFile(dir=magasin, mode="w", delete=False) as fichier:
            json.dump(selection, fichier)
            fichier.flush()
            os.fsync(fichier.fileno())
        try:
            os.replace(fichier.name, magasin / "selection.json")
            synchroniser(magasin)
        finally:
            Path(fichier.name).unlink(missing_ok=True)


def prochaine(session, secours):
    magasin = depot(session)
    try:
        choix = etat(magasin)
    except (OSError, ValueError):
        choix = ()
    for identifiant in choix:
        if identifiant:
            try:
                return verifier(magasin, identifiant)
            except (OSError, ValueError, SyntaxError, ET.ParseError):
                continue
    return secours


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--session", action="store_true", help="Appliquer au prochain login natif, hors Xephyr")
    p.add_argument("action", choices=["installer", "retour", "etat", "fenetre"])
    p.add_argument("source", type=Path, nargs="?")
    args = p.parse_args()
    magasin = depot(args.session)
    if os.geteuid() == 0:
        p.error("Utiliser le compte de la session, sans sudo.")
    try:
        if args.action == "fenetre":
            from mises_a_jour import afficher
            return afficher(args.session)
        if args.action == "installer":
            if args.session and not (BASE/"ouvrir.py").is_file():
                p.error("Installe d’abord le paquet de base qui inclut ouvrir.py.")
            choisir(magasin, (args.source or RACINE).resolve(), BASE if args.session else RACINE)
        elif args.action == "retour":
            choisir(magasin)
        a, b = etat(magasin)
        print("Sélection", a or "version fournie")
        print("Précédente", b or "aucune")
        print("Prochain lancement", prochaine(args.session, BASE if args.session else RACINE))
    except (ValueError, SyntaxError, OSError, ET.ParseError) as err:
        p.error(str(err))


if __name__ == "__main__":
    main()
