# 🗃️ Sauvegardes sur le serveur {: #kept-backups }

Une sauvegarde effectuée depuis l’application ou en ligne de commande reste sur le serveur jusqu’à ce que vous la supprimiez, ou jusqu’à ce que le [nettoyage automatique](#backup-cleanup) la supprime. Les administrateurs voient la liste dans **Paramètres › Administration › Sauvegarde**, sous *Sauvegardes sur ce serveur*, et la même liste dans **Fichiers › Sauvegardes**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="files" data-name="backups" alt="Fichiers, onglet Sauvegardes : les sauvegardes conservées sur le serveur avec leur date, origine, type et taille, ainsi que les boutons Télécharger et Supprimer" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

!!! warning "💽 Téléchargez-la et conservez-la ailleurs"

    Une sauvegarde qui reste sur le même disque que vos données n’est pas une vraie sauvegarde : si le disque est perdu, les données et leurs sauvegardes disparaissent ensemble. Téléchargez l’archive et conservez-la sur un autre disque, un NAS ou hors site ([Copies hors du serveur](off_server.md#keep-copies)).

---

## 📋 Lire la liste {: #list }

Chaque ligne correspond à une sauvegarde, avec **Télécharger** et **Supprimer** ; **Supprimer** la retire immédiatement du serveur. Ce qui mérite quelques mots :

- 🧭 **Créée depuis** : **Application**, **Ligne de commande** ou **Avant une restauration** : la sauvegarde de sécurité que le démarrage d’une restauration fait des données qu’il remplace, supprimée une fois la restauration réglée ([Le démarrage après une restauration](next_start.md#what-changes)). Pour le **Panneau d’hébergement**, voir « Données d’une version antérieure » dans [Sur le disque](#on-disk).
- 🩺 Une sauvegarde dont la base de données a échoué au contrôle d’intégrité n’est pas ajoutée à la liste, sauf s’il s’agit de la sauvegarde de sécurité d’une restauration : elle peut seulement être [téléchargée pendant une heure](create_app.md#warnings).
- 🔐 Le type : simple, avec mot de passe ([sécurisée](secure.md#secure)) ou [scellée](../backup_sealed.md#sealed).
- 📏 Cliquez sur le SHA-256 pour copier la somme de contrôle complète, puis comparez-la avec celle du fichier téléchargé.
- 📦 **Une fois restaurée** : l’espace occupé par le contenu une fois décompressé, soit ce dont une restauration aura besoin ; ce chiffre correspond à l’espace nécessaire pour la base de données, les fichiers téléversés, les rapports de courtier et les autres fichiers. Une sauvegarde sans ce chiffre affiche « — ».
- 🔄 **Actualiser**, en haut de la liste, relit celle-ci : une sauvegarde effectuée en ligne de commande n’apparaît qu’à ce moment-là.

---

## 📁 Sur le disque {: #on-disk }

Chaque sauvegarde possède son propre dossier dans `backups/` du répertoire de données : le moment de la création (UTC), l’origine (`ui` pour l’application, `cli` pour la ligne de commande, `pre-restore` avant une restauration) et un code court qui distingue deux sauvegardes créées à la même seconde. L’archive qu’il contient conserve son nom habituel, `.zip`, `.lfbk` ou `.tar` :

```text
backups/librefolio-backup-20261015-121500-ui-1a2b3c4d/librefolio-backup-20261015-121500.zip
```

`backups/.jobs/` contient l’état d’une sauvegarde en cours, d’une sauvegarde échouée (supprimée au bout d’une heure) et d’une sauvegarde demandée par le panneau d’hébergement ; leurs fichiers sont dans le [dossier de travail](../filesystem.md#work-folder). Le panneau télécharge sa sauvegarde puis la supprime ; celle qu’il n’a pas supprimée est retirée environ une heure après sa fin, et son archive dès le prochain démarrage de LibreFolio.

Une sauvegarde du panneau d’hébergement n’apparaît jamais dans cette liste, et le nettoyage automatique ne la prend jamais en compte. Les sauvegardes effectuées en ligne de commande restent au même endroit : [Où sont conservées les sauvegardes](../cli_backup/create.md#backup-kept).

??? info "Données d’une version antérieure"

    Sur une instance exploitée par un fournisseur d’hébergement, une sauvegarde du panneau d’hébergement conservée par une version antérieure affiche **Panneau d’hébergement** dans **Créée depuis**, et son dossier a pour origine `panel`.

    Les fichiers `librefolio-backup-*.zip` isolés dans `backups/`, laissés par une version antérieure, ne figurent pas dans la liste et LibreFolio ne les supprime jamais : supprimez-les vous-même lorsque vous n’en avez plus besoin.

    Une sauvegarde d’une base de données endommagée, conservée par une version antérieure, figure dans la liste comme les autres. Le nettoyage ne la compte jamais comme la sauvegarde saine.

---

## 🧹 Nettoyage automatique {: #backup-cleanup }

**Dans le panneau « Nettoyage automatique » replié**, dans la section **Sauvegardes sur ce serveur**, vous définissez deux limites, toutes deux facultatives :

| Limite | Effet | Désactivé |
| --- | --- | --- |
| **Limite d’espace total (Mo)** | Lorsque le poids des sauvegardes conservées dépasse cette limite, les plus anciennes sont supprimées jusqu’à ce que le reste tienne dans la limite | `0` |
| **Conserver les sauvegardes (jours)** | Une sauvegarde plus ancienne que cette durée est supprimée | `0` |

- 🛡️ **Le nettoyage conserve toujours la sauvegarde la plus récente**, quelles que soient les limites. Il conserve aussi la plus récente dont la base de données est saine, quand la dernière est endommagée ou a été faite avant une restauration, et la sauvegarde de sécurité d’une restauration pas encore réglée.
- 📥 Sur un disque presque plein, une nouvelle sauvegarde peut ne pas trouver de place. LibreFolio supprime alors d’abord ce que les limites supprimeraient de toute façon, si cela suffit ; sinon rien n’est supprimé et la sauvegarde échoue ([L’espace nécessaire à une sauvegarde](space.md#backup-space)).
- ⏰ Le nettoyage s’exécute après chaque sauvegarde et au démarrage de LibreFolio, au plus une fois par heure : une modification enregistrée s’applique dans l’heure.
- 🏠 **Auto-hébergé :** les deux limites sont désactivées jusqu’à ce que vous les définissiez.
- 🔍 Seules les sauvegardes de la liste sont nettoyées : jamais les archives isolées dans `backups/`, une sauvegarde en cours, une sauvegarde échouée ou une sauvegarde du panneau d’hébergement, qui disparaît d’elle-même environ une heure après sa fin. Les sauvegardes effectuées en ligne de commande suivent les mêmes limites.
- ♻️ Une restauration à court de place peut aussi supprimer des sauvegardes conservées, la plus récente comprise, mais seulement avec votre autorisation : [Quand la sauvegarde de sécurité n’a pas la place](next_start.md#safety-room).

!!! example "Une limite de 7 jours"

    Vous effectuez une sauvegarde chaque nuit et définissez **Conserver les sauvegardes (jours)** sur *7*. Après la sauvegarde suivante, celles qui datent de plus de sept jours sont supprimées ; si les sauvegardes s’arrêtent pendant un mois, la dernière est conservée.
