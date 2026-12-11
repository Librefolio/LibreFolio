# 💾 Sauvegarder, restaurer et déplacer votre instance

Une sauvegarde est une archive unique contenant tout votre LibreFolio : la base de données et les fichiers de chaque utilisateur. C'est un simple zip ou, pour une [sauvegarde sécurisée](secure.md#secure), un fichier `.lfbk` chiffré avec un mot de passe de votre choix.

**Vous la créez depuis l'application, en quelques clics, et vous la restaurez également depuis l'application** : aucun terminal n'est nécessaire. La ligne de commande est là pour les cas que l'application ne couvre pas, comme les sauvegardes programmées.

Vous trouverez ici :

- le [démarrage rapide depuis l'application](#quick-start), avec les boutons à actionner ;
- [ce que contient l'archive](#contents) et [ce qui suit](#what-follows) ;
- comment en [créer une](#create), depuis l'application ou la ligne de commande, et comment [conserver des copies hors du serveur](off_server.md#keep-copies) ;
- comment la [vérifier](check.md#check) et comment la [restaurer](#restore), depuis l'application ou la ligne de commande.

Toutes les options et tous les messages des commandes : [Outils d’administration en ligne de commande : sauvegardes](../cli_backup/index.md#backup).

!!! tip "🗓️ Faites-en une avant chaque mise à jour"

    LibreFolio ne ramène jamais une base de données à une version antérieure. Une sauvegarde faite avant une mise à jour est votre moyen de revenir à la version que vous aviez : voir [Mise à jour de LibreFolio](../../user/installation.md#updating).

!!! info "📚 Ce guide est réparti sur plusieurs pages"

    Outre cette page : [Sauvegardes : sauvegardes scellées](../backup_sealed.md), [Sauvegardes : déplacement et dépannage](../backup_moving.md).

## 🖱️ Démarrage rapide : sauvegarder depuis l'application {: #quick-start }

La sauvegarde est un outil **d'administrateur** : elle contient les données de chaque utilisateur, donc seuls les administrateurs voient l'onglet **Sauvegarde**. En trois étapes :

1. Ouvrez **Paramètres**, puis, dans le groupe **Administration** de la barre d'onglets, choisissez **Sauvegarde**.
2. Dans **Sauvegarder l'instance**, choisissez **En clair** (un simple `.zip`) ou **Sécurisée** (un `.lfbk` protégé par un mot de passe de votre choix, saisi deux fois), puis cliquez sur **Créer une sauvegarde**.
3. Quand **Sauvegarde prête** s'affiche, cliquez sur **Télécharger** : le fichier est enregistré sur votre ordinateur. LibreFolio conserve aussi une copie sur le serveur, dans **Sauvegardes sur ce serveur**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="backup-create" alt="Paramètres, Administration, onglet Sauvegarde : la carte Sauvegarder l'instance avec les types En clair et Sécurisée et le bouton Créer une sauvegarde" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

La même liste des copies conservées sur le serveur se trouve dans **Fichiers › Sauvegardes**, où vous pouvez **Télécharger** ou **Supprimer** chacune d'elles :

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="files" data-name="backups" alt="Fichiers, onglet Sauvegardes : les sauvegardes conservées sur le serveur avec leur date, leur origine, leur type et leur taille, ainsi que les boutons Télécharger et Supprimer" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Tous les détails suivent : [quel type choisir](secure.md#secure), [où restent les copies](kept.md#kept-backups) et [comment restaurer](#restore), le tout depuis le même onglet. À retenir dès maintenant :

- 💽 une copie qui reste sur le disque du serveur n'est pas une vraie sauvegarde : téléchargez-la et conservez-la ailleurs ([Conserver des copies hors du serveur](off_server.md#keep-copies)) ;
- 🔑 le mot de passe d'une sauvegarde sécurisée ne peut pas être récupéré : conservez-le séparément du fichier ;
- 🗓️ faites-en une avant chaque mise à jour.

---

## 📦 Ce que contient une sauvegarde {: #contents }

L'archive est un zip avec l'arborescence du [répertoire de données](../filesystem.md) : décompressée dans un répertoire de données vide, elle reconstitue votre instance. Une [sauvegarde sécurisée](secure.md#secure) est le même zip, chiffré avec un mot de passe, dans un fichier `.lfbk`. Une [sauvegarde scellée](../backup_sealed.md#sealed) est une sauvegarde sécurisée dont le mot de passe ne peut être déchiffré qu'avec une clé privée qui vous appartient, dans un fichier `.tar`.

| Dans l'archive | Ce que c'est |
| --- | --- |
| `sqlite/app.db` | La base de données : utilisateurs, courtiers, transactions, actifs, cours, taux de change et paramètres. Une copie cohérente, prise pendant que LibreFolio continue de fonctionner |
| `custom-uploads/` | Les fichiers téléversés dans l'application |
| `broker_reports/` | Les rapports de courtier |
| `scenario_catalog/` | Vos scénarios de stress, si vous en avez ajouté |
| `secrets/instance.key` | Uniquement dans une [sauvegarde sécurisée](secure.md#secure), et seulement si LibreFolio a généré la clé d'instance : la clé qui chiffre les clés enregistrées des fournisseurs de données. Une restauration ne fait que la lire : l'installation qui reçoit la sauvegarde conserve la sienne |
| `manifest.json` | La description de l'archive : version de LibreFolio et date de création, révision de migration de la base de données, lignes par table, totaux de contrôle du grand livre (la trésorerie de chaque courtier par devise et la quantité de chaque position), taille et somme de contrôle SHA-256 de chaque fichier, et indication de la présence ou non de la clé d'instance dans l'archive |

Jamais dans l'archive :

- 🔑 `secrets/` : une [sauvegarde sécurisée](secure.md#secure) ne contient que la clé générée par LibreFolio, `secrets/instance.key`, jamais une clé que vous avez définie vous-même avec `LIBREFOLIO_INSTANCE_KEY` ou `LIBREFOLIO_INSTANCE_KEY_FILE` (« La clé d'instance » dans [Variables d'environnement](../configuration/index.md)) ;
- 📝 `logs/` et `scheduler_state.json` (la dernière exécution des synchronisations planifiées) ;
- 💾 `backups/`, où LibreFolio [conserve les sauvegardes qu'il produit](kept.md#kept-backups), et `.restore/`, le dossier de travail d'une restauration ;
- ⚙️ la configuration : `.env` et les variables d'environnement, y compris les paramètres [e-mail](../email/index.md), qui ne vivent que dans l'environnement.

### 🧭 Ce qui suit {: #what-follows }

- 🔒 **Gardez-la privée.** Une archive en clair contient les données de chaque utilisateur, sans chiffrement : conservez-la, ainsi que chaque copie, avec la même confidentialité que le serveur. Une archive [sécurisée](secure.md#secure) ne s'ouvre qu'avec son mot de passe : conservez le mot de passe séparément de l'archive.
- ⚙️ **Emportez votre configuration avec vous.** Conservez une copie de votre `.env` avec les archives : sur une autre installation, redéfinissez les options dont vous avez besoin, y compris celles de l'e-mail ([Où se trouve la configuration](../email/index.md#where-it-lives)).
- 🏠 **Toute installation peut l'accepter**, depuis Paramètres ou depuis la ligne de commande, si elle exécute la même version de LibreFolio ou une version plus récente, quelle que soit la personne qui a créé l'archive.

---

## ⬇️ Créer une sauvegarde {: #create }

Deux moyens produisent la même archive :

| Où | Ce que vous obtenez |
| --- | --- |
| **Paramètres › Administration › Sauvegarde**, dans l'application (administrateurs) | L'archive téléchargée sur votre ordinateur, et une copie [conservée sur le serveur](kept.md#kept-backups) |
| **Terminal sur le serveur** : `backup create` | L'archive sur le serveur, ou à l'emplacement indiqué avec `--output` |

Dans les deux cas, la sauvegarde peut être [sécurisée](secure.md#secure) : le même zip, chiffré avec un mot de passe de votre choix. Seule la ligne de commande permet de la rendre [scellée](../backup_sealed.md#sealed) : chiffrée avec un mot de passe aléatoire que seule une clé privée qui vous appartient peut ouvrir, pour les sauvegardes réalisées sans personne au clavier.

LibreFolio continue de fonctionner pendant la sauvegarde. Une seule sauvegarde s'exécute à la fois, quelle que soit la personne qui l'a lancée.

---

## ♻️ Restaurer sur cette installation {: #restore }

Une restauration remplace les données de l'installation par celles de l'archive : base de données et fichiers, pour chaque utilisateur. Deux moyens, qui vérifient d'abord l'archive sur une copie et ne changent rien avant votre confirmation ; le prochain démarrage de LibreFolio applique la restauration :

| Où | Qui | Après confirmation |
| --- | --- | --- |
| **Paramètres › Administration › Sauvegarde**, dans l'application | Administrateurs | LibreFolio s'arrête aussitôt, pour ce démarrage |
| **Terminal sur le serveur** : `backup restore` | Quiconque a accès au serveur | Vous le redémarrez quand cela vous convient |

Sur une instance hébergée par quelqu'un d'autre, la ligne de commande se trouve sur son serveur : utilisez Paramètres › Administration › Sauvegarde, ou demandez-lui.

---

## 🔗 Voir aussi

- 📄 **[Sauvegardes : sauvegardes scellées](../backup_sealed.md)** — Sauvegardes scellées : une clé au lieu d'un mot de passe
- 📄 **[Sauvegardes : déplacement et dépannage](../backup_moving.md)** — Ramenez votre LibreFolio chez vous, quand quelque chose ne va pas
- 🛠️ **[Outils d’administration en ligne de commande : sauvegardes](../cli_backup/index.md)** — « Sauvegarder l'instance » : toutes les options et tous les messages de `backup create`, `inspect`, `restore`, `decrypt` et `pending`, et « Sauvegarder avec Docker »
- 📂 **[Structure du système de fichiers](../filesystem.md)** — Le répertoire de données, `secrets/` et une copie faite à la main
- 🐳 **[Installation avec Docker](../../user/installation.md)** — Installer LibreFolio et le mettre à jour
- 👥 **[Utilisateurs et invitations](../users/index.md)** — Réactiver ou supprimer des comptes et envoyer de nouveaux liens
- 📧 **[E-mail](../email/index.md)** — Les variables d'e-mail, qu'aucune archive ne contient
- 📝 **[Variables d'environnement](../configuration/index.md)** — « La clé d'instance » et toutes les options de `.env`
- 🧑‍💻 Pour les développeurs : **[Restaurer une sauvegarde](../../developer/architecture/security/backup-restore.md#backup-restore)** — L'échange, le journal, le retour en arrière et le redémarrage
- 🧑‍💻 Pour les développeurs : **[Sauvegardes sécurisées (`.lfbk`)](../../developer/architecture/security/secure-backups.md#secure-backups)** — L'enveloppe, le mot de passe et la clé d'instance qu'une sauvegarde sécurisée transporte
- 🧑‍💻 Pour les développeurs : **[Sauvegardes scellées (`.tar`)](../../developer/architecture/security/sealed-backups.md#sealed-backups)** — Les trois membres, age via `pyrage` et le lecteur strict
