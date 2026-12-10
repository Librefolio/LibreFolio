# 📊 La barre d'occupation de l'espace {: #space-used }

**Dans Fichiers**, au-dessus des onglets, les administrateurs voient la barre **Espace utilisé** : la place occupée par votre instance. Elle se met à jour avec **Actualiser** et chaque fois que la liste des sauvegardes conservées change. La légende donne la taille de chaque partie :

| Partie | Ce qu'elle compte |
| --- | --- |
| **Base de données** | La base de données et les fichiers qu'elle conserve à côté |
| **Fichiers téléversés** | Les fichiers téléversés dans l'application, comme ceux de la page **Fichiers** |
| **Rapports de courtier** | Les relevés téléversés pour importer des transactions |
| **Sauvegardes** | Tout ce qui se trouve dans `backups/` : les [sauvegardes conservées sur le serveur](kept.md#kept-backups), une sauvegarde en cours et une sauvegarde échouée |
| **Restauration en cours** | Une [restauration](index.md#restore) non terminée ou pas encore abandonnée : l'archive téléversée et sa version décompressée |
| **Autres fichiers LibreFolio** | Le reste du répertoire de données : journaux, état et similaires |

Trois apparences de la barre :

| Situation | La barre | La ligne en dessous |
| --- | --- | --- |
| 💽 **Aucune limite** (valeur par défaut en auto-hébergé) | Tout le disque des données : les parties de LibreFolio en couleur, **Autres sur le disque** en gris, **Libre** vide | La part du disque utilisée par LibreFolio |
| 📏 **Avec une limite** | La limite, remplie à hauteur des données | *utilisé sur la limite* |
| 📁 **Aucune limite et disque inconnu** (LibreFolio ne peut pas l'interroger) | Le dossier de LibreFolio seul, réparti entre ses parties, sans espace libre | — |

**Définissez la limite** dans **Fichiers › Avancé** (panneau replié sous la barre), champ **Espace total LibreFolio (Mo)** : un nombre entier de mégaoctets, `0` pour aucune limite, puis **Enregistrer** ; une notification verte confirme. C'est l'espace maximal que LibreFolio peut occuper au total. Le même champ se trouve dans **Paramètres › Administration › [Paramètres globaux](../settings/index.md)**, catégorie **Mémoire** : l'un ou l'autre emplacement la modifie.

- 🚧 **Au-delà de la limite**, LibreFolio refuse ce qui ajouterait des données : un fichier téléversé, un rapport de courtier, une sauvegarde lancée manuellement (après avoir tenté le [nettoyage automatique](kept.md#backup-cleanup)) et une [restauration](index.md#restore) dont le résultat la dépasserait. Le message indique à quelle valeur augmenter l'espace total et, si le disque manque de place, combien d'espace libre supplémentaire il faut. Ne sont jamais bloqués : les transactions, les cours et la base de données, les sauvegardes d'un panneau d'hébergement et de la ligne de commande (le nettoyage les suit) et une restauration déjà confirmée. La limite ne supprime rien d'elle-même.
- ⚠️ La barre avertit que la limite est dépassée et suggère de supprimer des sauvegardes ou des fichiers, ou d'augmenter la limite. Elle représente alors vos données, afin qu'aucune partie ne soit omise : un repère *Limite 20 Mo* montre où tombe la limite, les lignes rouges après lui indiquent de combien vous la dépassez.
- 💬 **Un refus est signalé là où vous êtes** : dans la fenêtre de téléversement ou d'import, ou sur la carte de sauvegarde. Un administrateur trouve **Ouvrir les paramètres**, qui ouvre **Paramètres › Administration › Paramètres globaux** avec la ligne **Espace total LibreFolio (Mo)** visible et mise en évidence : déverrouillez l'onglet pour la modifier ; un utilisateur lit combien d'espace libérer, ou à qui demander. Avec une limite définie par l'hébergeur de l'instance, le message indique de s'adresser à lui.
- 🔒 **Définie dans la configuration du serveur** : avec `LIBREFOLIO_STORAGE_LIMIT_MB` dans l'environnement, sa valeur constitue la limite, le champ est en lecture seule, ici comme dans Paramètres globaux, et une note indique qu'elle est définie par l'hébergeur de l'instance ([Variables d'environnement](../configuration/index.md)). Une valeur qui n'est pas un nombre entier est ignorée et le champ fonctionne comme ci-dessus.
- 🧹 **Le nettoyage et la barre travaillent ensemble.** En général, les sauvegardes grossissent : le [nettoyage automatique](kept.md#backup-cleanup) les maintient sous contrôle, et chaque sauvegarde supprimée dans **Paramètres › Administration › Sauvegarde** ou dans **Fichiers › Sauvegardes** raccourcit **Sauvegardes** dans la barre. Près de la limite, commencez par là.
