# 💾 Sauvegarder, restaurer et déplacer votre instance

Une sauvegarde est une archive unique contenant tout votre LibreFolio : la base de données et les fichiers de chaque utilisateur. Vous la créez et la restaurez depuis l'application, en quelques clics ; la ligne de commande couvre ce que l'application ne fait pas, comme les sauvegardes planifiées.

!!! tip "🗓️ Faites-en une avant chaque mise à jour"

    LibreFolio ne ramène jamais une base de données à une version antérieure. Une sauvegarde faite avant une mise à jour est votre moyen de revenir à la version que vous aviez : voir [Mise à jour de LibreFolio](../../user/installation.md#updating).

---

## 🖱️ Démarrage rapide : sauvegarder depuis l'application {: #quick-start }

La sauvegarde est un outil **d'administrateur** : elle contient les données de chaque utilisateur, donc seuls les administrateurs voient l'onglet **Sauvegarde**.

1. Ouvrez **Paramètres**, puis, dans le groupe **Administration** de la barre d'onglets, choisissez **Sauvegarde**.
2. Dans **Sauvegarder l'instance**, choisissez **En clair** (un simple `.zip`) ou **Sécurisée** (un `.lfbk` protégé par un mot de passe de votre choix, saisi deux fois), puis cliquez sur **Créer une sauvegarde**.
3. Quand **Sauvegarde prête** s'affiche, cliquez sur **Télécharger** : le fichier est enregistré sur votre ordinateur. LibreFolio conserve aussi une copie sur le serveur, dans **Sauvegardes sur ce serveur**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="backup-create" alt="Paramètres, Administration, onglet Sauvegarde : la carte Sauvegarder l'instance avec les types En clair et Sécurisée et le bouton Créer une sauvegarde" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

À retenir dès maintenant :

- 💽 une copie qui reste sur le disque du serveur n'est pas une vraie sauvegarde : téléchargez-la et conservez-la ailleurs ([Conserver des copies hors du serveur](off_server.md#keep-copies)) ;
- 🔑 le mot de passe d'une sauvegarde sécurisée ne peut pas être récupéré : conservez-le séparément du fichier ;
- 🗓️ faites-en une avant chaque mise à jour.

---

## ⬇️ 1. Faire une sauvegarde {: #create }

Deux moyens produisent la même archive. LibreFolio continue de fonctionner pendant la sauvegarde ; une seule sauvegarde s'exécute à la fois, quelle que soit la personne qui l'a lancée.

| Où | Ce que vous obtenez | Page |
| --- | --- | --- |
| **Paramètres › Administration › Sauvegarde**, dans l'application (administrateurs) | L'archive téléchargée sur votre ordinateur, et une copie conservée sur le serveur | [Sauvegarde depuis l'application](create_app.md#settings-backup) |
| **Terminal sur le serveur** : `backup create` | L'archive sur le serveur, ou à l'emplacement indiqué avec `--output` | [Sauvegarde depuis la ligne de commande](create_cli.md#command-line) |

- 🔐 Dans les deux cas, la sauvegarde peut être [sécurisée](secure.md#secure) : le même zip, chiffré avec un mot de passe de votre choix.
- 🔏 Seule la ligne de commande permet de la rendre [scellée](../backup_sealed.md#sealed) : seule une clé privée qui vous appartient l'ouvre, pour les sauvegardes réalisées sans personne au clavier.

---

## 🔎 2. Vérifier une sauvegarde {: #check-step }

Deux commandes vérifient une archive et ne changent rien : `backup inspect` dit si elle est intacte, `backup restore --dry-run` si cette installation peut la restaurer. Vérifiez de temps en temps les copies que vous conservez, et une archive avant un déplacement : [Vérifier une sauvegarde](check.md#check).

---

## ♻️ 3. Restaurer sur cette installation {: #restore }

Une restauration remplace les données de l'installation par celles de l'archive : base de données et fichiers, pour chaque utilisateur. Les deux moyens vérifient d'abord l'archive sur une copie et ne changent rien avant votre confirmation ; le prochain démarrage de LibreFolio applique la restauration.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="restore-card" alt="La carte Restaurer une archive de Paramètres › Administration › Sauvegarde, avant le choix d'une archive"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

| Où | Qui | Après confirmation | Page |
| --- | --- | --- | --- |
| **Paramètres › Administration › Sauvegarde**, dans l'application | Administrateurs | LibreFolio redémarre aussitôt, et ce démarrage l'applique | [Restaurer depuis l'application](restore_app.md#restore-settings) |
| **Terminal sur le serveur** : `backup restore` | Quiconque a accès au serveur | Vous le redémarrez quand cela vous convient | [Restaurer depuis la ligne de commande](restore_cli.md#restore-command) |

Sur une instance hébergée par quelqu'un d'autre, la ligne de commande se trouve sur son serveur : utilisez Paramètres › Administration › Sauvegarde, ou demandez-lui.

- 📏 Archives plus volumineuses que ce que l'installation accepte : [Limites de taille d'une restauration](restore_limits.md#restore-upload-limit).
- 🔄 Ce que fait le démarrage après la confirmation, et qui redémarre LibreFolio : [Le démarrage après une restauration](next_start.md#next-start).
- 🩺 La base de données de cette installation est endommagée : [Une base de données endommagée](damaged_database.md#damaged-database).
- 🏠 Déménager vers une autre installation, et ce que signifie chaque refus : [Déplacement et dépannage](../backup_moving.md).

---

## 🗃️ Conserver les sauvegardes {: #keep }

Les sauvegardes créées depuis l'application ou la ligne de commande restent sur le serveur, listées dans **Fichiers › Sauvegardes**, jusqu'à ce que vous les supprimiez ou que le nettoyage les retire.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="files" data-name="backups" alt="Fichiers, onglet Sauvegardes : les sauvegardes conservées sur le serveur avec leur date, leur origine, leur type et leur taille, ainsi que les boutons Télécharger et Supprimer" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- 🗃️ Les copies que le serveur conserve, et le nettoyage qui retire les anciennes : [Sauvegardes conservées sur le serveur](kept.md#kept-backups).
- 📊 La place qu'elles occupent, et la limite que vous pouvez fixer : [Espace utilisé](space.md#space-used).
- 🗄️ Des copies sur un autre disque, un NAS ou hors site, aussi avec restic : [Conserver des copies hors du serveur](off_server.md#keep-copies).

---

## 📦 Ce que contient une sauvegarde {: #contents }

L'archive est un zip avec l'arborescence du [répertoire de données](../filesystem.md) : décompressée dans un répertoire de données vide, elle reconstitue votre instance.

Une [sauvegarde sécurisée](secure.md#secure) est le même zip, chiffré avec un mot de passe, dans un fichier `.lfbk`. Une [sauvegarde scellée](../backup_sealed.md#sealed) est une sauvegarde sécurisée dont le mot de passe ne peut être déchiffré qu'avec une clé privée qui vous appartient, dans un fichier `.tar`.

| Dans l'archive | Ce que c'est |
| --- | --- |
| `sqlite/app.db` | La base de données : utilisateurs, courtiers, transactions, actifs, cours, taux de change et paramètres. Une copie cohérente, prise pendant que LibreFolio continue de fonctionner |
| `custom-uploads/` | Les fichiers téléversés dans l'application |
| `broker_reports/` | Les rapports de courtier |
| `scenario_catalog/` | Vos scénarios de stress, si vous en avez ajouté |
| `secrets/instance.key` | Uniquement dans une [sauvegarde sécurisée](secure.md#secure), et seulement si LibreFolio a généré la clé d'instance ([La clé d'instance](instance_key.md#instance-key)) |
| `manifest.json` | La description de l'archive : version de LibreFolio et date de création, révision de migration de la base de données, lignes par table, totaux de contrôle du grand livre (la trésorerie de chaque courtier par devise et la quantité de chaque position), taille et somme de contrôle SHA-256 de chaque fichier, et indication de la présence ou non de la clé d'instance dans l'archive |

Jamais dans l'archive :

- 🔑 `secrets/`, hormis la clé générée d'une sauvegarde sécurisée : jamais une clé que vous avez définie vous-même avec `LIBREFOLIO_INSTANCE_KEY` ou `LIBREFOLIO_INSTANCE_KEY_FILE` ;
- 📝 `logs/` et `scheduler_state.json` (la dernière exécution des synchronisations planifiées) ;
- 💾 `backups/`, où LibreFolio [conserve les sauvegardes qu'il produit](kept.md#kept-backups), `.restore/`, qui garde l'état d'une restauration, et `.sqlite-tmp/`, les fichiers temporaires de SQLite ;
- ⚙️ la configuration : `.env` et les variables d'environnement, y compris les paramètres [e-mail](../email/index.md).

### 🧭 Ce qui suit {: #what-follows }

- 🔒 **Gardez-la privée.** Une archive en clair contient les données de chaque utilisateur, sans chiffrement : conservez-la, ainsi que chaque copie, avec la même confidentialité que le serveur. Une archive [sécurisée](secure.md#secure) ne s'ouvre qu'avec son mot de passe : conservez le mot de passe séparément de l'archive.
- ⚙️ **Emportez votre configuration avec vous.** Conservez une copie de votre `.env` avec les archives : sur une autre installation, redéfinissez les options dont vous avez besoin, y compris celles de l'e-mail ([Où se trouve la configuration](../email/index.md#where-it-lives)).
- 🏠 **Toute installation peut l'accepter**, depuis Paramètres ou depuis la ligne de commande, si elle exécute la même version de LibreFolio ou une version plus récente, quelle que soit la personne qui a créé l'archive.
- 🗝️ **Les secrets enregistrés nécessitent la clé d'instance.** Les clés d'API des fournisseurs de données enregistrées dans l'application ne s'ouvrent qu'avec la clé qui les a chiffrées : [La clé d'instance](instance_key.md#instance-key).

---

## 🔗 Voir aussi

- 🛠️ **[Outils d’administration en ligne de commande : sauvegardes](../cli_backup/index.md)** — toutes les options et tous les messages de `backup create`, `inspect`, `restore`, `decrypt` et `pending`
- 📂 **[Structure du système de fichiers](../filesystem.md)** — Le répertoire de données, `secrets/` et une copie faite à la main
- 🐳 **[Installation avec Docker](../../user/installation.md)** — Installer LibreFolio et le mettre à jour
- 📝 **[Variables d'environnement](../configuration/index.md)** — « La clé d'instance » et toutes les options de `.env`
- 🧑‍💻 Pour les développeurs : **[Restaurer une sauvegarde](../../developer/architecture/security/backup-restore.md#backup-restore)** — La sauvegarde de sécurité, le journal, le retour en arrière et le redémarrage
- 🧑‍💻 Pour les développeurs : **[Sauvegardes sécurisées (`.lfbk`)](../../developer/architecture/security/secure-backups.md#secure-backups)** — L'enveloppe, le mot de passe et la clé d'instance qu'une sauvegarde sécurisée transporte
- 🧑‍💻 Pour les développeurs : **[Sauvegardes scellées (`.tar`)](../../developer/architecture/security/sealed-backups.md#sealed-backups)** — Les trois membres, age via `pyrage` et le lecteur strict
