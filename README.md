# The DE

Un bureau **Xfce sous X11** à essayer dans une fenêtre. Xfwm4 gère les fenêtres, Picom floute ce qui passe derrière les deux panneaux Xfce. Le texte et les icônes restent nets. Le paysage nocturne et les icônes du dock sont dessinés en SVG.

![Bureau Xfce avec deux panneaux flottants au-dessus du lac](apercus/bureau.png)

En haut, le menu des applications, les fenêtres ouvertes, la zone de notification, deux espaces de travail, l’horloge et les réglages. En bas, le dock donne accès à la recherche, aux fichiers, au terminal, à Mousepad, à l’apparence et à une mire de flou.

Le lanceur de fichiers choisit **Odysseus** si la commande `odysseus` est disponible. Il ouvre alors le dossier personnel de l’essai en vue liste sombre. Sinon, il lance Thunar.

![Odysseus ouvert depuis le dock en 1280 × 720](apercus/odysseus.png)

## Essayer dans une fenêtre

Depuis une session graphique X11, installer les dépendances manquantes. Ces paquets restent installés sur la machine. Vérifier la liste proposée par APT avant de valider.

```sh
sudo apt update
sudo apt install --no-install-recommends git python3 python3-gi gir1.2-gtk-3.0 \
  librsvg2-common dbus-daemon xserver-xephyr xauth x11-utils xfwm4 xfdesktop4 \
  xfce4-panel xfce4-settings xfce4-appfinder xfce4-terminal thunar mousepad picom \
  x11-xserver-utils pulseaudio-utils
```

Depuis la racine du dépôt, avec son compte habituel et sans sudo, lancer

```sh
/usr/bin/python3 essayer.py --taille 1280x720
```

Sans `--taille`, le lanceur choisit la taille en fonction de l’écran. Xephyr ouvre un serveur X11 dans une fenêtre. Le bureau d’essai utilise son propre bus D-Bus, ses réglages Xfce et son propre dossier personnel. La composition de Xfwm4 est désactivée uniquement dans cette fenêtre. Il n’y a rien à changer dans la session de connexion.

**Les applications ont les droits de ton compte.** Elles peuvent accéder à tes vrais fichiers. Réserve cet essai à des documents de test. Enregistre ton travail et quitte les applications avant de fermer Xephyr ou de taper Ctrl+C dans le terminal de départ.

Chaque lancement crée un profil distinct sous `${XDG_DATA_HOME:-~/.local/share}/the-de/essais/`. Le terminal affiche son chemin et celui du journal `.cache/session.log`. Les profils sont conservés pour éviter d’effacer les fichiers que tu y aurais enregistrés. Après avoir vérifié leur contenu, tu peux supprimer ceux dont tu n’as plus besoin.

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

La première connexion prépare le profil dans `~/.config/the-de/x11` et le cache dans `~/.cache/the-de/x11` par défaut. Les connexions suivantes conservent les modifications. Les applications qui respectent `XDG_CONFIG_HOME` peuvent apparaître avec des préférences neuves. Le dossier personnel, les données des applications et les services de l’utilisateur restent partagés. Une session concurrente sur le même compte peut réutiliser un service déjà démarré avec une autre configuration.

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
