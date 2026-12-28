"""Génère les réglages d’un nouveau profil, avant le démarrage de xfconfd."""
import json
from pathlib import Path
import shutil
import xml.etree.ElementTree as ET

from versions import MODULES

ROOT = Path(__file__).resolve().parent


def prop(node, key, value=None):
    kind = {str: "string", bool: "bool", int: "int", list: "array", type(None): "empty"}
    typ = kind[type(value)]
    if isinstance(value, int) and type(value) is int and key not in {"configver", "workspace_count", "margin_top", "margin_bottom", "placement_ratio"}:
        typ = "uint"
    child = ET.SubElement(node, "property", name=key, type=typ)
    if typ == "array":
        for v in value:
            ET.SubElement(child, "value", type=kind[type(v)], value=str(v))
    elif value is not None:
        child.set("value", str(value).lower() if typ == "bool" else str(value))
    return child


def prepare(home, w, h, *, config_finale=None, origine=(0, 0), sorties=()):
    # Dans Xephyr, le dossier personnel de l'essai sert aussi à la préparation.
    # Pour la session native, home est un répertoire temporaire de préparation.
    native = config_finale is not None
    x0, y0 = origine
    cfg = home / ".config"
    conf = cfg / "xfce4/xfconf/xfce-perchannel-xml"
    conf.mkdir(parents=True)
    (cfg / "gtk-3.0").mkdir()
    shutil.copyfile(ROOT / "gtk.css", cfg / "gtk-3.0/gtk.css")
    if not native:
        # Le dossier de l’essai reste dans le profil Xephyr, même en anglais.
        (home / "Bureau").mkdir(exist_ok=True)
        (cfg / "user-dirs.dirs").write_text('XDG_DESKTOP_DIR="$HOME/Bureau"\n'
                                           'XDG_DOCUMENTS_DIR="$HOME/Documents"\n'
                                           'XDG_PICTURES_DIR="$HOME/Images"\n')
    else:
        dossiers = config_finale.parents[1] / "user-dirs.dirs"
        if dossiers.is_file():
            shutil.copyfile(dossiers, cfg / dossiers.name)

    def channel(name):
        return ET.Element("channel", name=name, version="1.0")

    def save(tree):
        ET.indent(tree)
        ET.ElementTree(tree).write(conf / (tree.get("name") + ".xml"), encoding="UTF-8")

    from paysage import PAYSAGES, dessiner
    atelier = cfg if native else home / ".local/share/the-de"
    atelier.mkdir(parents=True, exist_ok=True)
    fond = atelier / "Nocturne.svg"
    for nom in PAYSAGES:
        dessiner(atelier / (nom + ".svg"), nom)
    if native:
        fond = config_finale / fond.name
    desktop = channel("xfce4-desktop")
    icones = prop(desktop, "desktop-icons")
    prop(icones, "style", 2).set("type", "int")
    prop(icones, "icon-size", 46)
    prop(icones, "show-tooltips", True)
    back = prop(desktop, "backdrop")
    prop(back, "single-workspace-mode", True)
    screen = prop(back, "screen0")
    for monitor in dict.fromkeys(("screen", "default", "0", "Virtual-1", *sorties)):
        wp = prop(prop(screen, "monitor" + monitor), "workspace0")
        prop(wp, "last-image", str(fond))
        prop(wp, "image-style", 5).set("type", "int")
    save(desktop)

    settings = channel("xsettings")
    net = prop(settings, "Net")
    prop(net, "ThemeName", "Adwaita-dark")
    prop(net, "IconThemeName", "Adwaita")
    prop(prop(settings, "Gtk"), "FontName", "Sans 10")
    save(settings)

    xfwm = channel("xfwm4")
    general = prop(xfwm, "general")
    for k, v in dict(use_compositing=False, workspace_count=2, margin_top=58,
                     margin_bottom=96, theme="Default", wrap_windows=False, placement_ratio=100,
                     placement_mode="center").items():
        prop(general, k, v)
    prop(general, "workspace_names", ["I", "II"])
    save(xfwm)

    if native:
        session = channel("xfce4-session")
        profil = prop(prop(session, "sessions"), "Failsafe")
        prop(profil, "Client0_Command", ["xfwm4", "--compositor=off"])
        save(session)

    p = channel("xfce4-panel")
    prop(p, "configver", 2)
    panels = prop(p, "panels", [1, 2])
    prop(panels, "dark-mode", True)
    plugins = prop(p, "plugins")

    def panel(n, y, size, length, icon, ids):
        el = prop(panels, f"panel-{n}")
        for k, v in {"position": f"p={8+n};x={x0+w//2};y={y0+y}", "length": length,
                     "position-locked": True, "size": size, "icon-size": icon,
                     "plugin-ids": ids}.items():
            prop(el, k, v)

    def plugin(n, name, **options):
        el = prop(plugins, f"plugin-{n}", name)
        for k, v in options.items():
            prop(el, k.replace("_", "-"), v)

    def shortcut(n, name, cmd, icon):
        folder = cfg / f"xfce4/panel/launcher-{n}"
        folder.mkdir(parents=True)
        filename = f"the-de-{n}.desktop"
        image = ROOT / f"icones/{icon}.svg"
        if not native:
            shutil.copyfile(image, folder / "icone.svg")
            image = folder / "icone.svg"
        (folder / filename).write_text(
            f"[Desktop Entry]\nType=Application\nName={name}\nExec={cmd}\n"
            f"Icon={image}\nPath={Path.home() if native else home}\nTerminal=false\n")
        plugin(n, "launcher", items=[filename], show_label=False)

    panel(1, 31, 40, 97, 21, [1, 2, 3, 4, 5, 6, 8, 7])
    plugin(1, "applicationsmenu", button_title="The DE", show_button_title=True,
           button_icon=str(ROOT / "icones/iris.svg"))
    plugin(2, "tasklist", grouping=1, show_labels=True)
    plugin(3, "separator", expand=True, style=0)
    plugin(4, "systray", square_icons=True)
    plugin(5, "pager", rows=1, miniature_view=False, numbering=False)
    plugin(6, "clock", mode=2, digital_layout=3,
           digital_time_format="<span size=\"large\">%a  %d %b    <b>%H:%M</b></span>")
    def outil(nom, raccourci=False):
        if native:
            return f"/usr/bin/python3 /usr/share/the-de/ouvrir.py {nom}"
        chemin = atelier if raccourci else Path(".local/share/the-de")
        return f'/usr/bin/python3 "{chemin}/{nom}.py"'

    if not native:
        shutil.copytree(ROOT / "icones", atelier / "icones")
        for module in MODULES:
            shutil.copyfile(ROOT / module, atelier / module)
    shortcut(8, "Périphériques", outil("peripheriques"), "peripheriques")
    shortcut(7, "Réglages", "xfce4-settings-manager", "reglages")

    clavier = channel("xfce4-keyboard-shortcuts")
    commandes = prop(prop(clavier, "commands"), "default")
    commande = outil("ensemble", True)
    prop(commandes, "<Super>space", commande)
    prop(commandes, "<Super>d", commande + " --bureau")
    prop(commandes, "<Primary><Alt>t", outil("terminal", True))
    save(clavier)

    panel(2, h-49, 68, 1, 46, [18, 11, 12, 13, 14, 15, 19, 16, 17])
    shortcut(18, "Vue d’ensemble", outil("ensemble"), "ensemble")
    shortcut(19, "Noyaux", outil("noyaux"), "noyaux")
    shortcut(11, "Chercher une application", "xfce4-appfinder", "recherche")
    fm = "odysseus" if shutil.which("odysseus") else "thunar"
    if fm == "odysseus" and not native:
        # Fenêtre contenue entre les panneaux, y compris dans un Xephyr 1280 × 720.
        (cfg / "odysseus").mkdir()
        (cfg / "odysseus/settings.json").write_text(json.dumps({
            "theme": "dark", "view_mode": "list", "window_width": min(960, w-100),
            "window_height": min(600, h-210)
        }))
    shortcut(12, "Odysseus" if fm == "odysseus" else "Fichiers", fm, "dossiers")
    shortcut(13, "Terminal", outil("terminal"), "terminal")
    shortcut(14, "Notes", "mousepad", "notes")
    shortcut(15, "Thèmes et bureau", outil("apparence"), "palette")
    plugin(16, "separator", style=1)
    if native:
        shortcut(17, "Quitter la session", "xfce4-session-logout", "session")
    else:
        shutil.copyfile(ROOT / "mire.py", atelier / "mire.py")
        shortcut(17, "Tester le flou", "/usr/bin/python3 .local/share/the-de/mire.py", "activite")
    save(p)
