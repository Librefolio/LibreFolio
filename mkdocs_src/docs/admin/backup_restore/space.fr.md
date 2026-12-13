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
| **Sauvegardes** | Tout ce qui se trouve dans `backups/` : les [sauvegardes conservées sur le serveur](kept.md#kept-backups), une sauvegarde en cours, une sauvegarde échouée et une sauvegarde d'un panneau d'hébergement pas encore supprimée |
| **Restauration en cours** | Une [restauration](index.md#restore) pas encore terminée ni abandonnée : l'archive téléversée et sa version décompressée |
| **Autres fichiers de LibreFolio** | Le reste du répertoire de données : journaux, état et autres |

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
