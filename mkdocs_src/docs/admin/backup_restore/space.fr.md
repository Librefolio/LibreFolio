# 📊 La barre « Espace occupé » {: #space-used }

Dans **Fichiers**, au-dessus des onglets, les administrateurs voient la barre **Espace occupé** : la place qu'occupe votre instance, partie par partie. Elle se met à jour avec **Actualiser** et chaque fois que la liste des sauvegardes conservées change. En général, ce sont les sauvegardes qui grossissent : surveillez-les ici.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="files" data-name="storage-bar" alt="Page Fichiers : la barre Espace occupé répartie entre base de données, fichiers téléversés, relevés des courtiers et sauvegardes, avec sa légende" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🧩 Ce que compte chaque partie {: #parts }

| Partie | Ce qu'elle compte |
| --- | --- |
| **Base de données** | La base de données et les fichiers qu'elle conserve à côté d'elle |
| **Fichiers téléversés** | Les fichiers téléversés dans l'application, comme ceux de la page **Fichiers** |
| **Relevés des courtiers** | Les relevés téléversés pour importer des transactions |
| **Sauvegardes** | Tout ce qui se trouve dans `backups/` : les [sauvegardes conservées sur le serveur](kept.md#kept-backups) et l'état des dernières sauvegardes |
| **Restauration en cours** | Une [restauration](index.md#restore) pas encore terminée ni abandonnée : le rapport de sa vérification et, pendant que le démarrage l'applique, un dossier copié depuis un autre disque |
| **Autres fichiers de LibreFolio** | Le reste du répertoire de données : journaux, état et autres |

Une sauvegarde en cours de construction, une sauvegarde d'un panneau d'hébergement, une archive téléversée pour une restauration et sa copie décompressée se trouvent dans le [dossier de travail](../filesystem.md#work-folder), en dehors du répertoire de données : la barre ne les compte pas. La sauvegarde de sécurité qu'une restauration fait à son démarrage est dans **Sauvegardes** jusqu'à ce que la restauration soit réglée.

Ce que la barre représente :

| Situation | La barre | La ligne en dessous |
| --- | --- | --- |
| 💽 **Aucune limite** (par défaut pour une instance auto-hébergée) | L'ensemble du disque où se trouvent les données : les parties de LibreFolio colorées, **Autres sur le disque** en gris, **Libre** vide | La part du disque utilisée par LibreFolio |
| 📏 **Avec une limite** | La limite, remplie à hauteur des données | *utilisé par rapport à la limite* |
| 📁 **Aucune limite et disque inconnu** (LibreFolio ne peut pas l'interroger) | Le dossier de LibreFolio seul, réparti en ses parties, sans espace libre | — |

---

## 📏 Définir une limite {: #storage-limit }

1. Dans **Fichiers**, ouvrez **Avancé**, le panneau fermé sous la barre.
2. Saisissez **Espace total de LibreFolio (Mo)** : un nombre entier de mégaoctets, `0` pour aucune limite.
3. Cliquez sur **Enregistrer** ; un message vert confirme.

C'est l'espace maximal que LibreFolio peut occuper au total. Le même champ se trouve dans **Paramètres › Administration › [Paramètres globaux](../settings/index.md)**, catégorie **Mémoire** : le modifier à l'un ou l'autre endroit modifie la limite.

!!! info "🔒 Une limite définie dans la configuration du serveur"

    Avec `LIBREFOLIO_STORAGE_LIMIT_MB` dans l'environnement, sa valeur fait office de limite : le champ est en lecture seule, ici comme dans les Paramètres globaux, et une note indique qu'elle est définie par la personne qui héberge l'instance ([Variables d'environnement](../configuration/index.md)). Une valeur qui n'est pas un nombre entier est ignorée, et le champ fonctionne comme ci-dessus.

---

## 🚧 Au-delà de la limite {: #past-the-limit }

LibreFolio refuse ce qui ajouterait des données : un fichier téléversé, un rapport de courtier, une sauvegarde lancée à la main (après avoir tenté le [nettoyage automatique](kept.md#backup-cleanup)) et une [restauration](index.md#restore) dont le résultat dépasserait la limite. La limite ne supprime rien d'elle-même.

- ✅ **Jamais bloqués** : les transactions, les cours et la base de données, les sauvegardes de la ligne de commande (le nettoyage s'y applique aussi) et celles d'un panneau d'hébergement, ainsi qu'une restauration déjà confirmée.
- 💬 **Le refus s'affiche là où vous êtes** : dans la fenêtre de téléversement ou d'import, ou sur la carte de sauvegarde. Il indique à quelle valeur porter l'espace total et, si le disque manque de place, de combien d'espace libre supplémentaire il a besoin.
- ⚙️ Un administrateur dispose de **Ouvrir les paramètres**, qui ouvre les **Paramètres globaux** avec la ligne **Espace total de LibreFolio (Mo)** visible et mise en évidence : déverrouillez l'onglet pour la modifier. Un utilisateur y lit combien d'espace libérer, ou qu'il doit s'adresser à un administrateur ; avec une limite définie par la personne qui héberge l'instance, le message indique de s'adresser à elle.
- ⚠️ La barre signale que la limite est dépassée et se met alors à représenter vos données, afin qu'aucune partie ne soit omise : un repère *Limite 20 Mo* montre où tombe la limite, et les lignes rouges qui suivent indiquent de combien vous la dépassez.
- 🧹 **Commencez par les sauvegardes.** Chaque sauvegarde supprimée dans **Paramètres › Administration › Sauvegarde** ou dans **Fichiers › Sauvegardes** raccourcit la partie **Sauvegardes** de la barre ; le [nettoyage automatique](kept.md#backup-cleanup) les maintient ensuite sous contrôle.

## 💽 La réserve du disque {: #disk-reserve }

LibreFolio garde toujours 64 Mo libres sur le disque de ses données, avec une limite ou sans. Il refuse les mêmes ajouts que ci-dessus, sauf une sauvegarde, lorsqu'ils laisseraient moins, même en dessous de la limite. Une sauvegarde est jugée sur sa taille réelle, une fois construite : [L'espace nécessaire à une sauvegarde](#backup-space).

- 💬 Le message dit combien libérer sur le disque. Il n'a pas de **Ouvrir les paramètres** : une limite plus haute n'aiderait pas.
- 🧹 Libérez de la place en supprimant des sauvegardes ou des fichiers dans LibreFolio, ou d'autres fichiers du même disque.
- ✅ Ce que la limite n'arrête jamais, la réserve ne l'arrête jamais non plus.

!!! example "Un disque presque plein"

    Le disque a 100 Mo libres et vous téléversez un fichier de 50 Mo. Après lui, il resterait 50 Mo, sous la réserve de 64 Mo : le téléversement est refusé, et le message vous demande de libérer au moins 14 Mo.

---

## 🛠️ L'espace nécessaire à une sauvegarde {: #backup-space }

Une sauvegarde est construite dans le [dossier de travail](../filesystem.md#work-folder), en dehors du répertoire de données. Seule une sauvegarde conservée sur le serveur prend alors de la place sur le disque de vos données.

1. **Sur le disque du dossier de travail** : une copie de la base de données, puis le zip à côté d'elle ; la copie disparaît une fois dans le zip. La sauvegarde démarre quand la copie y tient avec 64 Mo de marge, et s'arrête s'il reste moins de 64 Mo pendant qu'elle écrit le zip. Une sauvegarde sécurisée a besoin à nouveau de la taille du zip pour son `.lfbk` ; une sauvegarde scellée, à nouveau de la taille du `.lfbk` pour son `.tar`.
2. **Sur le disque des données**, pour une sauvegarde conservée sur un autre disque : la taille de l'archive, et la réserve de 64 Mo encore libre après elle. Si elle n'y tient pas, LibreFolio consulte le [nettoyage automatique](kept.md#backup-cleanup) : quand supprimer ce que ses limites supprimeraient de toute façon libère assez de place, il le fait et conserve la nouvelle sauvegarde.

Sinon la sauvegarde échoue avec *Espace libre insuffisant*, et l'étape 2 ne supprime rien.

Avec une [limite](#past-the-limit) sur l'espace total, une sauvegarde lancée depuis l'application doit aussi y tenir : c'est vérifié avant qu'elle démarre, sur la taille de vos données telles qu'elles sont, sans compression.

Une sauvegarde qui n'est pas conservée, comme `backup create -o` ou celle d'un panneau d'hébergement, ne prend aucune place sur le disque des données ; seul un `-o` qui ne peut pas recevoir l'archive la laisse dans `backups/` ([Créer une archive](../cli_backup/create.md#create-output)).

!!! example "Une base de données de 300 Mo"

    Avec 300 Mo de base de données et 100 Mo de fichiers, la sauvegarde démarre avec 364 Mo libres dans le dossier de travail : 300 + 64. Elle continue tant que 64 Mo restent libres. Le zip terminé, disons 250 Mo, passe ensuite dans `backups/` : le disque des données a besoin de 314 Mo libres, le zip plus la réserve.

    Avec 200 Mo libres sur le disque des données, la limite **Conserver les sauvegardes (jours)** supprimerait deux anciennes sauvegardes de 80 Mo chacune. Sans elles, 360 Mo sont libres : elles sont supprimées et la nouvelle est conservée.

Quand le dossier de travail est sur le même disque que les données, l'archive est déplacée sans copie : l'étape 2 ne demande aucune place en plus et ne supprime rien. Si l'étape 1 n'y trouve pas de place, supprimez vous-même une sauvegarde.
