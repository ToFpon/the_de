"""Profils du terminal. Ce module se teste sans serveur X."""
import json
import os
import fcntl
import re
import tempfile


ANSI = ("#29263c #ff758f #72d6a5 #f4c27d #86aaff #cf94ff #64dcdc #d4d0e7 "
        "#686380 #ff95a9 #9fe5bb #ffe39d #a9c5ff #e4baff #95f2ed #ffffff").split()


def defauts():
    return {"Nocturne": dict(texte="#f4eeff", fond="#130f24", curseur="#c59afe",
                            opacite=86, police="Monospace 11", palette=ANSI[:]),
            "Forêt": dict(texte="#ddf7e8", fond="#0b211e", curseur="#88ecc8",
                          opacite=90, police="Monospace 11", palette=ANSI[:]),
            "Papier": dict(texte="#29223a", fond="#faf7ff", curseur="#684397",
                           opacite=98, police="Monospace 11",
                           palette=("#20212d #ad3055 #237447 #966512 #254f9c #8444a4 #107078 #747086 "
                                    "#504f63 #b6304f #2d7a54 #926615 #2853ae #734397 #196f75 #888397").split())}


def valide(p):
    def couleur(x):
        return isinstance(x, str) and re.fullmatch("#[0-9a-fA-F]{6}", x)
    return (isinstance(p, dict) and all(couleur(p.get(c)) for c in ("texte", "fond", "curseur"))
            and isinstance(p.get("palette"), list) and len(p["palette"]) == 16
            and all(couleur(c) for c in p["palette"]) and isinstance(p.get("police"), str)
            and 0 < len(p["police"]) <= 150 and type(p.get("opacite")) is int
            and 30 <= p["opacite"] <= 100)


def charger(path):
    try:
        contenu = json.loads(path.read_text(encoding="utf-8"))
        profils = contenu["profils"]
        if (isinstance(profils, dict) and contenu["defaut"] in profils
                and all(0 < len(n) <= 48 and valide(p) for n, p in profils.items())):
            return profils, contenu["defaut"]
    except (OSError, KeyError, ValueError, TypeError):
        pass
    return defauts(), "Nocturne"


def enregistrer(path, profils, defaut, attendus=None):
    if defaut not in profils or not all(n.strip() and len(n) <= 48 and valide(p) for n, p in profils.items()):
        raise ValueError("Profil incomplet.")
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with path.with_suffix(".lock").open("a") as verrou:
        fcntl.flock(verrou, fcntl.LOCK_EX)
        if attendus is not None and charger(path) != attendus:
            raise ValueError("Profils modifiés dans une autre fenêtre. Rouvre le terminal pour les charger.")
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as t:
            json.dump({"profils": profils, "defaut": defaut}, t, ensure_ascii=False, indent=2)
        os.replace(t.name, path)
