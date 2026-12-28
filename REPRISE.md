# Reprendre le chantier

## Bureau et versions

- Xephyr en 1280 × 720, avec Xfce 4.20 et Picom 12.5 sur serveur X11 virtuel. Vérifiés à l’écran, la création d’un dossier dans Bureau, le raccourci Super + D, la recherche sans accents, le retour à une fenêtre par Entrée, le paysage Boréale dans Xfce et la vue d’ensemble, les onglets et l’éditeur de profil du terminal. Les captures proviennent de ce banc.
- Le gestionnaire de noyaux a été ouvert en simulation avec les données fictives. Les contrôles APT, dpkg et GRUB sont testés avec des entrées simulées. Aucune installation, suppression ni modification du démarrage sur le banc. À valider dans une VM avec instantané, trois noyaux et accès au menu GRUB avant tout essai sur une machine de travail.
- Deux versions de test sélectionnées et inversées depuis la fenêtre. La suite sans écran teste aussi l’arrêt brutal du processus de mise à jour avant la bascule, un module supplémentaire, le repli si un fichier manque et le maintien de la version de session. Ces essais ne simulent pas une coupure d’alimentation du disque.
- Le nouveau paquet a été construit et extrait pour contrôler les ressources. La session native complète avec ces nouveaux lanceurs reste à essayer à la connexion.

## Essais antérieurs du panneau et de la session

- Le bureau d’essai reste accessible via `essayer.py`. Le nouveau bouton près des réglages et l’option `--peripheriques` lancent le même suivi en lecture seule.
- Chaque source a une seule lecture en cours au maximum. Le test de blocage laisse une autre source répondre, redemande dix fois la lecture lente, libère sa réponse périmée puis vérifie la reprise. La fenêtre ne lance aucune copie et ne monte aucun volume.
- Le paquet construit localement a été extrait sans installation. Sous Debian 13, le lanceur extrait a démarré Xfce 4.20 et Picom 12.5 deux fois sur le même serveur Xvfb en 1280 × 720, avec un dossier personnel temporaire et un bus de session privé. La fenêtre Périphériques a été ouverte depuis le panneau. Déconnexion via `xfce4-session-logout --logout --fast` sur ce banc uniquement. Un changement du CSS a survécu à la seconde connexion.
- Deux défauts reproduits sur le banc ont guidé le démarrage. Xfwm4 a besoin de `--compositor=off` dès son lancement pour éviter les erreurs observées avec Picom. Un Picom lancé en démarrage automatique survivait à la déconnexion si le serveur X restait actif. Le lanceur supervise maintenant son propre processus Picom et le ferme avec la session.

## Dépendances

La simulation avec le catalogue Debian 13 sur le banc déjà équipé de Xfce proposait 102 paquets nouveaux, dont NetworkManager, lorsque les applets réseau et Bluetooth figuraient dans les recommandations. Passées en suggestions, elles laissent 22 paquets nouveaux, The DE compris, et aucun retrait sur ce banc. Le résultat varie suivant la machine. Un fichier local de configuration APT était illisible pour le compte de test. L’installation effective reste à valider.

## Limites du banc

Le serveur virtuel n’a ni gestionnaire de connexion ni GPU physique. Le bus système était absent et le disque temporaire plein, avec des avertissements de ConsoleKit, des sockets ICE et de l’agent SSH. Le lancement sur Xvfb ne valide ni les autorisations de la session système, ni l’intégration des services sur une machine réelle. Le validateur générique des lanceurs signale la clé de session `DesktopNames` aussi présente dans le fichier de session Xfce de Debian.

## Prochain essai sur Zorin et Debian

1. Vérifier dans Xephyr le Wi-Fi, le débranchement d’un volume démonté proprement, la batterie sur secteur puis en décharge et le changement de sortie audio. L’affichage dans Xephyr reste virtuel.
2. Sur une VM ou un compte d’essai, vérifier la simulation APT, la sélection de The DE dans GDM ou LightDM, le retour au sélecteur puis à la session précédente. Vérifier qu’aucun réglage du bureau d’origine n’a changé.
3. Vérifier le verrouillage manuel, le mot de passe à la reprise de veille, les notifications, l’agent Polkit et l’applet réseau sur la distribution cible avant tout usage quotidien.
4. Essayer une station d’accueil et retirer le moniteur principal. Le positionnement initial est calculé à la création du profil. La réaction aux changements de topologie est actuellement laissée à Xfce. Vérifier les fenêtres maximisées et l’accessibilité des panneaux.
5. Pour chaque anomalie, relever la distribution, les versions de Xfce et Picom, le mode utilisé et les étapes de reproduction. Éviter de partager des noms privés d’appareils ou de volumes.
