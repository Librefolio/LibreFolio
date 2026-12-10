# 🗃️ Sauvegardes conservées sur le serveur {: #kept-backups }

Une sauvegarde créée depuis l'application ou la ligne de commande reste sur le serveur jusqu'à ce que vous la supprimiez, ou jusqu'à ce que le [nettoyage automatique](#backup-cleanup) la retire. Chacune possède son propre dossier dans `backups/` du répertoire de données : moment de création (UTC), origine (`ui` pour l'application, `cli` pour la ligne de commande, `panel` pour le panneau d'hébergement) et un code court qui distingue deux sauvegardes de la même seconde. L'archive qu'il contient conserve son nom habituel, `.zip`, `.lfbk` ou `.tar` :

```text
backups/librefolio-backup-20261015-121500-ui-1a2b3c4d/librefolio-backup-20261015-121500.zip
```

`backups/.jobs/` ne contient qu'une sauvegarde en cours ou une sauvegarde échouée, supprimée au bout d'une heure.

**Où les voir** : **Paramètres › Administration › Sauvegarde**, sous *Sauvegardes sur ce serveur*, ou **Fichiers › Sauvegardes**, la même liste ; administrateurs uniquement. **Actualiser**, en haut de la liste, la relit : une sauvegarde créée depuis la ligne de commande n'apparaît qu'à ce moment-là. Pour chaque sauvegarde :

- 📅 date et heure de création, et origine (**Créée depuis**) : **Application**, **Ligne de commande** ou, sur une instance exploitée par un hébergeur, **Panneau d'hébergement** ;
- 🔐 type : en clair, avec mot de passe ([sécurisée](secure.md#secure)) ou [scellée](../backup_sealed.md#sealed) ;
- 📏 taille et SHA-256 : cliquez pour copier la somme de contrôle complète et la comparer à celle du fichier téléchargé ;
- 📦 **Une fois restaurée** : l'espace occupé par son contenu une fois restauré, non compressé, c'est-à-dire ce que prendra une restauration ; pointez dessus pour voir ses parties : la base de données, les fichiers téléversés, les rapports de courtier et les autres fichiers. Une sauvegarde sans cette information affiche « — » ;
- ⬇️ **Télécharger** et 🗑️ **Supprimer**, qui retire la sauvegarde du serveur aussitôt.

!!! warning "💽 Téléchargez-la et conservez-la ailleurs"

    Une sauvegarde qui reste sur le même disque que vos données n'est pas une vraie sauvegarde : quand le disque est perdu, les données et leurs sauvegardes disparaissent ensemble. Téléchargez l'archive et conservez-la sur un autre disque, un NAS ou hors site ([Conserver des copies hors du serveur](off_server.md#keep-copies)).

??? info "Données d'une version précédente"

    Les fichiers `librefolio-backup-*.zip` isolés dans `backups/`, laissés par une version antérieure, ne figurent pas dans la liste et LibreFolio ne les supprime jamais : supprimez-les vous-même lorsque vous n'en avez plus besoin.

## 🧹 Nettoyage automatique {: #backup-cleanup }

**Dans le panneau replié Nettoyage automatique**, dans la section **Sauvegardes sur ce serveur** de **Paramètres › Administration › Sauvegarde** ou de **Fichiers › Sauvegardes**, vous définissez deux limites, toutes deux facultatives :

| Limite | Ce qu'elle fait | Désactivée |
| --- | --- | --- |
| **Limite d'espace total (Mo)** | Lorsque les sauvegardes conservées pèsent plus, les plus anciennes sont supprimées jusqu'à ce que le reste tienne | `0` |
| **Conserver les sauvegardes (jours)** | Une sauvegarde plus ancienne est supprimée | `0` |

- 🛡️ **La dernière sauvegarde est toujours conservée**, quelles que soient les limites.
- ⏰ Le nettoyage s'exécute après chaque sauvegarde et au démarrage de LibreFolio, au plus une fois par heure : une modification enregistrée s'applique dans l'heure.
- 🏠 **Auto-hébergé :** les deux limites sont désactivées tant que vous ne les définissez pas.
- 🔍 Seules les sauvegardes de la liste sont nettoyées : jamais les anciennes archives isolées dans `backups/`, une sauvegarde en cours ou une sauvegarde échouée.
- ⌨️ Les sauvegardes de la ligne de commande restent au même endroit et suivent les mêmes limites : [Où restent les sauvegardes](../cli_backup/create.md#backup-kept).
