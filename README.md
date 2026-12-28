# The DE

Un bureau **Xfce sous X11** à essayer dans une fenêtre. Xfwm4 gère les fenêtres, Picom floute ce qui passe derrière les deux panneaux Xfce. Le texte et les icônes restent nets. Le paysage nocturne et les icônes du dock sont dessinés en SVG.

![Bureau Xfce avec deux panneaux flottants au-dessus du lac](apercus/bureau.png)

En haut, le menu des applications, les fenêtres ouvertes, la zone de notification, deux espaces de travail, l’horloge et les réglages. En bas, le dock réunit la vue d’ensemble, la recherche d’applications, les fichiers, le terminal, Mousepad, les thèmes et les noyaux. La dernière icône lance une mire de flou dans Xephyr ou le dialogue de déconnexion en session native.

Le lanceur de fichiers choisit **Odysseus** si la commande `odysseus` est disponible. Il ouvre alors le dossier personnel de l’essai en vue liste sombre. Sinon, il lance Thunar.

![Odysseus ouvert depuis le dock en 1280 × 720](apercus/odysseus.png)

## Essayer dans une fenêtre

Depuis une session graphique X11, installer les dépendances manquantes. Ces paquets restent installés sur la machine. Vérifier la liste proposée par APT avant de valider.

```sh
sudo apt update
sudo apt install --no-install-recommends git python3 python3-gi gir1.2-gtk-3.0 \
  librsvg2-common dbus-daemon xserver-xephyr xauth x11-utils xfwm4 xfdesktop4 \
  xfce4-panel xfce4-settings xfce4-appfinder xfce4-terminal thunar mousepad picom \
  x11-xserver-utils pulseaudio-utils gir1.2-wnck-3.0 gir1.2-vte-2.91
```

Depuis la racine du dépôt, avec son compte habituel et sans sudo, lancer

```sh
/usr/bin/python3 essayer.py --taille 1280x720
```

Sans `--taille`, le lanceur choisit la taille en fonction de l’écran. Xephyr ouvre un serveur X11 dans une fenêtre. Le bureau d’essai utilise son propre bus D-Bus, ses réglages Xfce et son propre dossier personnel. La composition de Xfwm4 est désactivée uniquement dans cette fenêtre. Il n’y a rien à changer dans la session de connexion.

**Les applications ont les droits de ton compte.** Elles peuvent accéder à tes vrais fichiers. Réserve cet essai à des documents de test. Enregistre ton travail et quitte les applications avant de fermer Xephyr ou de taper Ctrl+C dans le terminal de départ.

Chaque lancement crée un profil distinct sous `${XDG_DATA_HOME:-~/.local/share}/the-de/essais/`. Le terminal affiche son chemin et celui du journal `.cache/session.log`. Les profils sont conservés pour éviter d’effacer les fichiers que tu y aurais enregistrés. Après avoir vérifié leur contenu, tu peux supprimer ceux dont tu n’as plus besoin.

## Bureau, fenêtres et thèmes

Le bureau Xfce affiche les fichiers et dossiers de **Bureau**. Dans Xephyr, essaie de créer un dossier par clic droit. Tu peux masquer les icônes dans **Thèmes et bureau** et les réafficher sans déplacer tes fichiers.

| Raccourci | Action |
| --- | --- |
| Super + D | Montrer le bureau ou rétablir les fenêtres |
| Super + Espace | Ouvrir ou fermer la vue d’ensemble |
| Ctrl + Alt + T | Ouvrir le terminal de The DE |
| Échap | Quitter la vue d’ensemble |

![Trois fenêtres et les bureaux I et II dans la vue d’ensemble](apercus/ensemble.png)

Dans la vue d’ensemble, tape quelques lettres du titre ou du nom d’une application, même sans les accents. Entrée active le premier résultat. Tab parcourt les commandes. Filtre par bureau pour retrouver une fenêtre ou rejoindre un espace vide. Les aperçus des fenêtres sont pris à l’ouverture et restent en mémoire. Les fenêtres réduites, les autres bureaux et les fenêtres impossibles à lire utilisent leur icône.

![Choix du paysage et des composants du thème](apercus/themes.png)

Choisis **Nocturne**, **Boréale** ou **Crépuscule**. Les trois paysages sont générés sur place. La vue d’ensemble reprend le paysage en l’assombrissant. Tu peux combiner le thème GTK, les bordures Xfwm4, les icônes et le pointeur installés, puis cliquer sur **Appliquer**. Les applications qui imposent leurs propres couleurs peuvent garder leur apparence.

## Terminal

![Personnalisation du terminal VTE avec palette ANSI et opacité](apercus/terminal.png)

**Profils** ouvre les réglages de l’onglet. Modifie le nom pour créer une copie de Nocturne, Forêt ou Papier. Le texte, le fond, le curseur, les 16 couleurs ANSI, la police et l’opacité se prévisualisent avant enregistrement. L’opacité nécessite un compositeur. Le profil de démarrage et les couleurs sont conservés dans le fichier `the-de/terminal.json` du profil XDG courant. Un nouvel essai Xephyr repart avec ses propres préférences.

| Raccourci | Action |
| --- | --- |
| Ctrl + Maj + T ou W | Ouvrir ou fermer un onglet |
| Ctrl + Maj + C ou V | Copier ou coller |
| Ctrl + Maj + P | Modifier un profil |
| Ctrl + Page précédente ou suivante | Changer d’onglet |
| Ctrl + plus, moins ou zéro | Agrandir, réduire ou rétablir la police |

## Noyaux Linux

![Gestionnaire en démonstration sur le banc sans images installées](apercus/noyaux.png)

**Dans Xephyr, les opérations sont uniquement simulées.** La liste vient de dpkg et du cache APT local. Si tous deux sont vides dans Xephyr, la fenêtre présente un jeu fictif identifié comme tel. Aucun téléchargement automatique.

Dans la **session native installée**, examiner la commande, le rapport de simulation et confirmer. The DE refait ses contrôles puis ouvre un terminal Xfce séparé avec sudo. Lire le résultat et actualiser la liste. Une installation peut changer le noyau par défaut et nécessiter de l’espace dans /boot. Faire les premiers essais dans une VM sauvegardée.

- **Installer** utilise APT avec interdiction de retrait. Le catalogue peut contenir des variantes inadaptées au matériel. Vérifie la compatibilité des pilotes et de Secure Boot.
- **Retirer** cible uniquement l’image nommée avec dpkg, après simulation APT sans autre installation ni retrait. L’outil préserve le noyau actif et au moins un secours avec image, initramfs et dossier de modules. Ces vérifications ne prouvent pas qu’un noyau démarrera. Les modules et en-têtes ne sont pas nettoyés automatiquement.
- **Essayer au prochain démarrage** propose grub-reboot si le menu est lisible, l’entrée identifiable et l’environnement GRUB compatible avec les contrôles du prototype. Le bouton peut manquer, notamment avec LVM ou un /boot non pris en charge. Si GRUB ne peut pas effacer son choix, celui-ci peut persister. Le menu avancé de GRUB permet de choisir un autre noyau. Aucun redémarrage automatique. Le changement de noyau nécessite un redémarrage.

Les options `--ensemble`, `--themes`, `--terminal` et `--noyaux` de `essayer.py` ouvrent directement l’outil voulu. N’en choisir qu’une à la fois.

## Mise à jour atomique de The DE

![Versions sélectionnée et précédente sur le banc de test](apercus/versions.png)

La mise à jour concerne le code et les ressources de The DE pour **ton compte**. Le noyau, APT, le paquet d’amorçage, les dépendances, les documents et les réglages personnels restent à part. Cette première version utilise un dossier local dont tu connais la provenance. Aucune récupération automatique. L’empreinte SHA-256 vérifie le contenu et ne certifie pas l’auteur.

Pour gérer le **bureau d’essai**, lance la fenêtre depuis le terminal du bureau hôte, hors de Xephyr. Choisis le dossier du dépôt que tu as vérifié. Au prochain essai, utilise `--active`. Sans cette option, tu testes directement les sources du répertoire courant.

```sh
/usr/bin/python3 versions.py fenetre
/usr/bin/python3 essayer.py --active --taille 1280x720
```

En ligne de commande, crée une première référence avant de mettre à jour tes sources. Après récupération d’une nouvelle révision, répète la commande d’installation. Une réinstallation identique conserve le retour arrière.

```sh
/usr/bin/python3 versions.py installer
/usr/bin/python3 versions.py etat
```

Pour revenir à la version précédente, utilise le bouton ou `/usr/bin/python3 versions.py retour`. Le premier enregistrement n’a pas de précédent si sa source est identique à la version fournie.

Pour la **session native**, installer d’abord le paquet de base décrit plus bas. Utiliser **The DE · Versions** ou ajouter `--session` avant la commande, par exemple `/usr/bin/python3 versions.py --session retour`. La sélection native est distincte de celle des essais. La bascule s’applique à la prochaine connexion, en conservant la version qui sert à la session ouverte.

Chaque version contient sa liste de fichiers `contenu.json`. The DE prépare et synchronise la copie, contrôle les empreintes, la syntaxe Python et les SVG, puis remplace en une opération le fichier qui désigne les deux versions. Si la sélection est incomplète au lancement, le lanceur essaie la précédente puis la version fournie. En cas de défaut fonctionnel après lancement, le retour est manuel. Les anciens dossiers sous `~/.local/share/the-de/versions/` restent sur disque pour préserver les sessions ouvertes. Aucun nettoyage automatique.

## Suivre les périphériques

Cliquer sur le petit écran à gauche des réglages dans le panneau supérieur. Pour l’ouvrir dès le lancement, utiliser

```sh
/usr/bin/python3 essayer.py --taille 1280x720 --peripheriques
```

La fenêtre consulte les six sources toutes les cinq secondes, ou à la demande avec **F5**. Échap ferme le suivi. Aucune surveillance en arrière-plan après fermeture. Les lectures sont indépendantes. Au bout de 2,4 secondes une réponse tardive est ignorée. Si une lecture reste bloquée, les demandes suivantes pour cette source attendent sa fin sans empiler les tâches.

| Carte | Mesure |
| --- | --- |
| Réseau | État et liaison principale indiqués par NetworkManager |
| Stockage | Volumes montés depuis `/dev` hors boucles et points de montage réseau reconnus dans `/proc/self/mountinfo` |
| Son | Sorties audio signalées par `pactl` sur PulseAudio ou PipeWire avec sa couche PulseAudio |
| Bluetooth | État de la radio et noms des appareils connectés via BlueZ |
| Énergie | Batterie globale signalée par UPower |
| Affichage | Moniteurs actifs du serveur X11 courant via XRandR |

Dans Xephyr, l’affichage est virtuel. Les autres cartes peuvent indiquer des informations **réelles de la machine**, y compris le nom du casque. Le panneau ne demande aucune écriture sur les périphériques. Il ne vérifie pas si un NAS répond. Il compte les montages NFS, CIFS, SMB3, SSHFS et davfs reconnus, sans parcourir leurs dossiers. Les connexions internes de GVfs et les périphériques non montés ne sont pas inclus. Si une source est absente, la carte indique « Indisponible ». Les outils `xrandr` et `pactl` viennent respectivement de `x11-xserver-utils` et `pulseaudio-utils`.

## Session X11 à l’écran de connexion

**Expérimental.** Le mode fenêtré ci-dessus reste le plus simple pour essayer le panneau. Le paquet facultatif ajoute une vraie session Xfce. Il utilise le dossier personnel de l’utilisateur connecté. Pour un premier essai, privilégier une VM avec instantané ou un compte de test séparé, sans session concurrente. Le verrouillage, la veille et le retour à l’écran de connexion doivent encore être validés sur le système cible.

![Session X11 avec le panneau Périphériques](apercus/peripheriques.png)

Cette capture provient d’un serveur X11 virtuel sans bus système ni serveur audio. Quatre sources y apparaissent donc indisponibles.

### Construire et examiner le paquet

Depuis la racine du dépôt, sur Debian ou Ubuntu, la construction locale utilise `dpkg-deb` et le Python du système. La dernière commande simule l’installation. Vérifier les modifications proposées par APT, en particulier les dépendances et d’éventuels retraits.

```sh
/usr/bin/python3 -m unittest -v
/usr/bin/python3 construire.py
dpkg-deb --contents the-de-session_essai_all.deb
apt-get -s install ./the-de-session_essai_all.deb
```

### Installer sur la machine de test

```sh
sudo apt install ./the-de-session_essai_all.deb
```

Le paquet ajoute `/usr/share/xsessions/the-de.desktop` et ses ressources. Il ne contient aucun script d’installation et ne sélectionne aucun bureau par défaut. Les dépendances peuvent ajouter d’autres composants Xfce. Les applets NetworkManager et Blueman sont des suggestions facultatives. Le panneau peut lire les services existants sans ces applets. Enregistrer ses documents, se déconnecter et choisir **The DE (X11)** dans un gestionnaire de connexion qui propose les sessions X11. Le bouton rouge du dock ouvre le dialogue de déconnexion Xfce.

La première connexion prépare le profil dans `~/.config/the-de/x11` et le cache dans `~/.cache/the-de/x11` par défaut. Les connexions suivantes conservent les modifications. Un profil créé avec un ancien prototype garde son dock et ses raccourcis. Les nouveaux outils sont aussi disponibles dans le menu des applications The DE. Les applications qui respectent `XDG_CONFIG_HOME` peuvent apparaître avec des préférences neuves. Le dossier personnel, les données des applications et les services de l’utilisateur restent partagés. Une session concurrente sur le même compte peut réutiliser un service déjà démarré avec une autre configuration.

Pour revenir à son bureau, se déconnecter puis choisir la session habituelle. Depuis celle-ci, la commande suivante retire le paquet en conservant le profil personnel et les dépendances.

```sh
sudo apt remove the-de-session
```

[État des essais et prochaines vérifications](REPRISE.md)

## Comparer le flou et la transparence

Cliquer sur la dernière icône turquoise du dock ou lancer directement la mire. La faire glisser par son bandeau puis appuyer sur Échap pour la fermer.

```sh
/usr/bin/python3 essayer.py --taille 1440x900 --mire
```

![La mire reste rayée hors du dock et se fond sous les icônes](apercus/flou.png)

Fermer le bureau d’essai puis relancer avec la même taille en conservant uniquement la transparence. Les rayures doivent alors rester distinctes sous le dock.

```sh
/usr/bin/python3 essayer.py --taille 1440x900 --mire --sans-flou
```

## Fonctionnement et limites

- `profil.py` prépare les panneaux, les lanceurs et les réglages avant le démarrage de Xfce. `paysage.py` dessine le fond d’écran. `gtk.css` applique la teinte violette et les transitions au survol.
- Picom utilise XRender et réserve le flou gaussien aux panneaux. À partir de Picom 12, `picom.conf` anime l’apparition et la disparition des fenêtres ordinaires et des dialogues sans canal alpha, hors plein écran. Pour Picom 10 et 11, `picom-10.conf` utilise un fondu.
- Essais en 1280 × 720 et 1440 × 900 sur Debian 13 avec Xfce 4.20 et Picom 12.5 dans un affichage X11 virtuel. Le binaire Picom 10 d’Ubuntu 24.04 a également été essayé avec Xfce sous Debian. La session Zorin complète et les performances sur matériel réel restent à vérifier.
- Seul le paquet facultatif installe une entrée de connexion. Le lanceur Xephyr fonctionne indépendamment.

Pour tester sans écran les profils, les états simulés et les lectures bloquées, exécuter

```sh
/usr/bin/python3 -m unittest -v
```
