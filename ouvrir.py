"""Amorce stable du paquet. Une session, une seule version des outils."""
import os
from pathlib import Path
import sys
from versions import BASE, OUTILS, prochaine


def main():
    nom, *args = sys.argv[1:] or [""]
    if nom == "--connexion-x11":
        racine = prochaine(True, BASE)
        os.environ["THE_DE_SESSION_DIR"] = str(racine)
        module, args = "session", [nom]
    elif nom in OUTILS:
        racine = Path(os.environ.get("THE_DE_SESSION_DIR") or BASE)
        module = nom
    else:
        sys.exit("Outil inconnu.")
    os.execv("/usr/bin/python3", ["/usr/bin/python3", str(racine/(module+".py")), *args])


if __name__ == "__main__":
    main()
