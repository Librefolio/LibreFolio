# 💾 Sauvegarder, restaurer et déplacer votre instance

Une sauvegarde est une archive unique contenant tout votre LibreFolio : la base de données et les fichiers de chaque utilisateur. C'est un simple zip ou, pour une [sauvegarde sécurisée](#secure), un fichier `.lfbk` chiffré avec un mot de passe de votre choix.

**Vous la créez depuis l'application, en quelques clics, et vous la restaurez également depuis l'application** : aucun terminal n'est nécessaire. La ligne de commande est là pour les cas que l'application ne couvre pas, comme les sauvegardes programmées.

Vous trouverez ici :

- le [démarrage rapide depuis l'application](#quick-start), avec les boutons à actionner ;
- [ce que contient l'archive](#contents) et [ce qui suit](#what-follows) ;
- comment en [créer une](#create), depuis l'application ou la ligne de commande, et comment [conserver des copies hors du serveur](#keep-copies) ;
- comment la [vérifier](#check) et comment la [restaurer](#restore), depuis l'application ou la ligne de commande.

Toutes les options et tous les messages des commandes : [Outils d’administration en ligne de commande : sauvegardes](cli_backup.md#backup).

!!! tip "🗓️ Faites-en une avant chaque mise à jour"

    LibreFolio ne ramène jamais une base de données à une version antérieure. Une sauvegarde faite avant une mise à jour est votre moyen de revenir à la version que vous aviez : voir [Mise à jour de LibreFolio](../user/installation.md#updating).

!!! info "📚 Ce guide est réparti sur plusieurs pages"

    Outre cette page : [Sauvegardes : sauvegardes scellées](backup_sealed.md), [Sauvegardes : déplacement et dépannage](backup_moving.md).

---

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

Tous les détails suivent : [quel type choisir](#secure), [où restent les copies](#kept-backups) et [comment restaurer](#restore), le tout depuis le même onglet. À retenir dès maintenant :

- 💽 une copie qui reste sur le disque du serveur n'est pas une vraie sauvegarde : téléchargez-la et conservez-la ailleurs ([Conserver des copies hors du serveur](#keep-copies)) ;
- 🔑 le mot de passe d'une sauvegarde sécurisée ne peut pas être récupéré : conservez-le séparément du fichier ;
- 🗓️ faites-en une avant chaque mise à jour.

---

## 📦 Ce que contient une sauvegarde {: #contents }

L'archive est un zip avec l'arborescence du [répertoire de données](filesystem.md) : décompressée dans un répertoire de données vide, elle reconstitue votre instance. Une [sauvegarde sécurisée](#secure) est le même zip, chiffré avec un mot de passe, dans un fichier `.lfbk`. Une [sauvegarde scellée](backup_sealed.md#sealed) est une sauvegarde sécurisée dont le mot de passe ne peut être déchiffré qu'avec une clé privée qui vous appartient, dans un fichier `.tar`.

| Dans l'archive | Ce que c'est |
| --- | --- |
| `sqlite/app.db` | La base de données : utilisateurs, courtiers, transactions, actifs, cours, taux de change et paramètres. Une copie cohérente, prise pendant que LibreFolio continue de fonctionner |
| `custom-uploads/` | Les fichiers téléversés dans l'application |
| `broker_reports/` | Les rapports de courtier |
| `scenario_catalog/` | Vos scénarios de stress, si vous en avez ajouté |
| `secrets/instance.key` | Uniquement dans une [sauvegarde sécurisée](#secure), et seulement si LibreFolio a généré la clé d'instance : la clé qui chiffre les clés enregistrées des fournisseurs de données. Une restauration ne fait que la lire : l'installation qui reçoit la sauvegarde conserve la sienne |
| `manifest.json` | La description de l'archive : version de LibreFolio et date de création, révision de migration de la base de données, lignes par table, totaux de contrôle du grand livre (la trésorerie de chaque courtier par devise et la quantité de chaque position), taille et somme de contrôle SHA-256 de chaque fichier, et indication de la présence ou non de la clé d'instance dans l'archive |

Jamais dans l'archive :

- 🔑 `secrets/` : une [sauvegarde sécurisée](#secure) ne contient que la clé générée par LibreFolio, `secrets/instance.key`, jamais une clé que vous avez définie vous-même avec `LIBREFOLIO_INSTANCE_KEY` ou `LIBREFOLIO_INSTANCE_KEY_FILE` (« La clé d'instance » dans [Variables d'environnement](configuration/index.md)) ;
- 📝 `logs/` et `scheduler_state.json` (la dernière exécution des synchronisations planifiées) ;
- 💾 `backups/`, où LibreFolio [conserve les sauvegardes qu'il produit](#kept-backups), et `.restore/`, le dossier de travail d'une restauration ;
- ⚙️ la configuration : `.env` et les variables d'environnement, y compris les paramètres [e-mail](email.md), qui ne vivent que dans l'environnement.

### 🧭 Ce qui suit {: #what-follows }

- 🔒 **Gardez-la privée.** Une archive en clair contient les données de chaque utilisateur, sans chiffrement : conservez-la, ainsi que chaque copie, avec la même confidentialité que le serveur. Une archive [sécurisée](#secure) ne s'ouvre qu'avec son mot de passe : conservez le mot de passe séparément de l'archive.
- ⚙️ **Emportez votre configuration avec vous.** Conservez une copie de votre `.env` avec les archives : sur une autre installation, redéfinissez les options dont vous avez besoin, y compris celles de l'e-mail ([Où se trouve la configuration](email.md#where-it-lives)).
- 🏠 **Toute installation peut l'accepter**, depuis Paramètres ou depuis la ligne de commande, si elle exécute la même version de LibreFolio ou une version plus récente, quelle que soit la personne qui a créé l'archive.
- 🗝️ **Secrets enregistrés et clé d'instance.** Ce que LibreFolio a chiffré avec la clé d'instance, comme la clé API d'une source de données enregistrée dans l'application, ne peut être lu qu'avec cette clé :

| Sauvegarde | La clé d'instance | Restaurée sur une installation disposant d'une autre clé |
| --- | --- | --- |
| [Sécurisée](#secure), clé générée par LibreFolio | Voyage avec les données | Les secrets sont rechiffrés avec la clé de l'installation qui la reçoit : rien à faire |
| En clair ; [scellée](backup_sealed.md#sealed) ; sécurisée avec une clé issue de l'environnement (`LIBREFOLIO_INSTANCE_KEY`, `LIBREFOLIO_INSTANCE_KEY_FILE`) ou inutilisable | Reste à l'écart | Les secrets restent enregistrés mais illisibles ; LibreFolio n'utilise jamais une valeur erronée. **Paramètres › Plugins** indique sous chacun d'eux *Enregistré, mais la clé de cette instance ne peut pas le lire. Si un administrateur peut remettre l'ancienne clé, c'est à faire d'abord ; sinon, saisissez-le à nouveau.* |

Si vous avez encore l'ancienne clé, remettez-la en place **avant** que quiconque saisisse à nouveau un secret : un secret saisi avec la nouvelle clé deviendrait illisible dès que l'ancienne sera rétablie. Ne saisissez à nouveau les secrets que si l'ancienne clé est perdue.

1. Arrêtez LibreFolio.
2. **Sur le serveur, dans `secrets/` du répertoire de données** : placez votre copie de `secrets/instance.key` à la place de celle qui a été générée. Ou, **dans `.env`**, redéfinissez l'ancienne valeur de la variable (« La clé d'instance » dans [Variables d'environnement](configuration/index.md)).
3. Redémarrez LibreFolio.

Si l'installation conserve sa propre clé, ou si ses secrets sont déjà chiffrés avec sa clé, elle utilise l'ancienne clé lors de la restauration : **depuis la ligne de commande**, restaurez avec `--instance-key-file` et votre copie de l'ancienne clé ; la vérification rechiffre ces secrets avec la clé de cette installation ([La clé d’instance d’une autre installation](cli_backup.md#backup-restore-instance-key)).

Pour les paramètres de toute l'instance, chaque démarrage journalise l'erreur *Secrets de plugin enregistrés que la clé d'instance ne peut pas lire : …*, avec leur nombre, jusqu'à ce qu'ils soient saisis à nouveau ou que l'ancienne clé soit rétablie. Aucun plugin livré avec LibreFolio n'en conserve aujourd'hui.

---

## ⬇️ Créer une sauvegarde {: #create }

Deux moyens produisent la même archive :

| Où | Ce que vous obtenez |
| --- | --- |
| **Paramètres › Administration › Sauvegarde**, dans l'application (administrateurs) | L'archive téléchargée sur votre ordinateur, et une copie [conservée sur le serveur](#kept-backups) |
| **Terminal sur le serveur** : `backup create` | L'archive sur le serveur, ou à l'emplacement indiqué avec `--output` |

Dans les deux cas, la sauvegarde peut être [sécurisée](#secure) : le même zip, chiffré avec un mot de passe de votre choix. Seule la ligne de commande permet de la rendre [scellée](backup_sealed.md#sealed) : chiffrée avec un mot de passe aléatoire que seule une clé privée qui vous appartient peut ouvrir, pour les sauvegardes réalisées sans personne au clavier.

LibreFolio continue de fonctionner pendant la sauvegarde. Une seule sauvegarde s'exécute à la fois, quelle que soit la personne qui l'a lancée.

### 🖱️ Depuis Paramètres › Administration › Sauvegarde {: #settings-backup }

1. Ouvrez **Paramètres › Administration › Sauvegarde** (seuls les administrateurs disposent de cet onglet), section **Sauvegarder l'instance**.
2. Choisissez le type :
    - **En clair** (par défaut) : *Un simple .zip : quiconque possède le fichier voit toutes les données, et sur une autre instance, les clés des fournisseurs de données doivent être saisies à nouveau.*
    - **Sécurisée** : *Un .lfbk chiffré avec un mot de passe de votre choix : seul ce mot de passe l'ouvre, et un mot de passe perdu ne peut pas être récupéré. Il contient aussi les clés des fournisseurs de données.* Voir [Sauvegardes sécurisées](#secure).
3. Pour une sauvegarde sécurisée, saisissez le mot de passe dans **Mot de passe de la sauvegarde**, puis à nouveau dans **Le même mot de passe à nouveau**. Les règles d'un mot de passe de compte s'appliquent, telles qu'indiquées par le serveur : l'indicateur sous le premier champ les liste au fur et à mesure de la saisie (*Au moins 12 caractères*, *Une lettre majuscule*, *Une lettre minuscule*, *Un chiffre*, *Un caractère spécial*) et affiche sa robustesse. Tant que les deux champs diffèrent, *Les deux mots de passe diffèrent.* s'affiche et **Créer une sauvegarde** reste désactivé.
4. Cliquez sur **Créer une sauvegarde**. Les champs de mot de passe se vident aussitôt ; la carte suit la sauvegarde phase par phase (une sauvegarde sécurisée se termine par *Chiffrement avec votre mot de passe*).
5. Quand **Sauvegarde prête** s'affiche, cliquez sur **Télécharger**. Le navigateur enregistre `librefolio-backup-20261015-121500.zip` (date et heure de début, en UTC), ou `.lfbk` pour une sauvegarde sécurisée, que la carte marque *Chiffré avec votre mot de passe : conservez-le en sécurité, LibreFolio ne peut pas le récupérer.*

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="backup-ready" alt="L'onglet Sauvegarde à l'état Sauvegarde prête : le nom, la taille et la date de l'archive, avec les boutons Télécharger et Supprimer du serveur" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Bon à savoir :

- 🔑 **Conservez le mot de passe d'une sauvegarde sécurisée** dans un gestionnaire de mots de passe, séparément de l'archive : LibreFolio n'en garde aucune copie, et sans lui, personne ne peut ouvrir l'archive, vous compris.
- 💾 Une copie reste sur le serveur, dans la liste des [sauvegardes conservées sur le serveur](#kept-backups), jusqu'à ce que vous la supprimiez ou que le [nettoyage automatique](#backup-cleanup) la retire : vous pourrez aussi la télécharger depuis là plus tard. Une copie sur le même disque que les données n'est pas une vraie sauvegarde : conservez-la ailleurs ([Conserver des copies hors du serveur](#keep-copies)). **Supprimer du serveur** la retire aussitôt ; **Créer une nouvelle sauvegarde** en lance une autre.
- ⚠️ **La sauvegarde est complète, avec des avertissements** : la base de données n'a pas passé son contrôle d'intégrité ou contient des références cassées et a été archivée telle quelle ; ou certains fichiers ont été omis ; ou, pour une sauvegarde sécurisée, la clé d'instance n'a pas pu être utilisée et a été omise ([Créer une sauvegarde sécurisée](backup_moving.md#secure-problems)). L'archive est écrite malgré tout : lisez les avertissements avant de vous y fier.
- 🚦 **Une autre sauvegarde est en cours** (depuis l'application ou la ligne de commande) : la carte l'indique, réessayez lorsqu'elle est terminée.

Ce que fait la carte lorsqu'une sauvegarde est déjà en cours :

| Sauvegarde en cours | La carte |
| --- | --- |
| En clair, lancée depuis cet onglet ou un autre onglet de l'application, dont la réponse n'est jamais arrivée (connexion interrompue au démarrage) | Pas perdue : le prochain **Créer une sauvegarde** la retrouve, la suit et propose son téléchargement |
| Sécurisée, non lancée depuis cet onglet | Jamais suivie : seul son mot de passe ouvre l'archive. La carte indique qu'une autre sauvegarde est en cours |
| N'importe laquelle, alors que la carte propose déjà une archive | Elle continue de proposer la sienne et indique seulement qu'une autre sauvegarde est en cours |
| Lancée depuis la ligne de commande | Non suivie : son archive va ailleurs |

La carte ne dit jamais quelle sauvegarde est en cours : la console du navigateur le fait (identifiant et origine).

### ⌨️ Depuis la ligne de commande {: #command-line }

**Dans le terminal du serveur**, depuis le dossier contenant `docker-compose.yml` (Docker) ou depuis le dossier LibreFolio (installation sur l'hôte) :

```bash
# Docker: the archive appears in its own folder of ./LibreFolio-data/backups/ on the host
docker compose exec librefolio python dev.py backup create

# Host installation: the archive goes into its own folder of backups/ in the data directory
pipenv run ./dev.py backup create

# A secure backup (.lfbk): the password is asked twice
docker compose exec librefolio python dev.py backup create --encrypt
```

La commande affiche le chemin de l'archive et son `SHA-256:`.

- 🗃️ Sans `--output`, l'archive reste sur le serveur, dans un dossier qui lui est propre à l'intérieur de `backups/` ([Sauvegardes conservées sur le serveur](#kept-backups)).
- 📁 `--output` (`-o`) copie l'archive dans un autre dossier qui existe déjà, ou sous un nom de votre choix ; rien ne reste dans `backups/`. Avec Docker, le chemin se trouve à l'intérieur du conteneur : utilisez un dossier monté depuis l'hôte.
- 🔒 Seul le propriétaire de l'archive peut la lire (`0600`) : avec Docker, l'utilisateur du conteneur.
- 🔐 `--encrypt` crée une [sauvegarde sécurisée](#secure), `librefolio-backup-<date>-<time>.lfbk`, et demande le mot de passe deux fois au terminal. À la place : `--password-file FILE`, un fichier contenant uniquement le mot de passe (les sauts de ligne à la fin ne comptent pas), comme un secret Docker ; ou `--password-stdin`, une ligne de l'entrée standard provenant d'un pipe (au terminal, la commande le demande sans l'afficher). L'une ou l'autre rend la sauvegarde sécurisée à elle seule, avec ou sans `--encrypt` ; elles ne s'utilisent pas ensemble.
- 🙈 Il n'existe pas de `--password` : tous les utilisateurs du serveur lisent les commandes en cours d'exécution (`ps`), et le shell les conserve dans son historique.
- 📏 Règles de mot de passe, comme dans Paramètres › Administration › Sauvegarde : au moins 12 caractères, une lettre majuscule, une lettre minuscule, un chiffre et un symbole. Sinon, la commande s'arrête avant d'écrire quoi que ce soit : `❌ The password of a backup needs at least 12 characters, with an uppercase and a lowercase letter, a digit and a symbol (password_too_weak: min_length, digit)`.
- 🤖 Sans terminal (cron, script), `--encrypt` seul s'arrête : `❌ A password is needed: give it with --password-file or --password-stdin, or run the command at a terminal (password_required)`.
- 📖 Toutes les options, tous les avertissements et toutes les erreurs : [Sauvegarder l’instance](cli_backup.md#backup) et [Sauvegarder avec Docker](cli_backup.md#backup-docker) dans Outils d’administration en ligne de commande : sauvegardes.

??? example "🐳 Le mot de passe des sauvegardes comme secret Docker"

    1. **À côté de `docker-compose.yml`**, écrivez uniquement le mot de passe dans un fichier, par exemple `backup_password.txt`, jamais dans `LibreFolio-data/` (quiconque aurait les données aurait aussi le mot de passe). Puis `chmod 600 backup_password.txt`, et conservez une copie du mot de passe ailleurs : perdu, il ne peut pas être récupéré.
    2. **Dans `docker-compose.yml`**, ajoutez les lignes indiquées et laissez le reste du service tel quel. Si le fichier contient déjà des listes `secrets:`, par exemple pour `JWT_SECRET_FILE` (« Secrets dans des fichiers » dans [Variables d'environnement](configuration/index.md)), ajoutez-y les lignes.

        ```yaml
        services:
          librefolio:
            secrets:                              # added
              - backup_password                   # added
        secrets:                                  # added
          backup_password:                        # added
            file: ./backup_password.txt           # added
        ```

        Exécutez `docker compose up -d` : le conteneur est recréé avec le secret.

    3. **Dans le terminal du serveur**, créez la sauvegarde avec le chemin du secret dans le conteneur :

        ```bash
        docker compose exec librefolio python dev.py backup create --password-file /run/secrets/backup_password
        ```

### 🗃️ Sauvegardes conservées sur le serveur {: #kept-backups }

Une sauvegarde créée depuis l'application ou la ligne de commande reste sur le serveur jusqu'à ce que vous la supprimiez, ou jusqu'à ce que le [nettoyage automatique](#backup-cleanup) la retire. Chacune possède son propre dossier dans `backups/` du répertoire de données : moment de création (UTC), origine (`ui` pour l'application, `cli` pour la ligne de commande, `panel` pour le panneau d'hébergement) et un code court qui distingue deux sauvegardes de la même seconde. L'archive qu'il contient conserve son nom habituel, `.zip`, `.lfbk` ou `.tar` :

```text
backups/librefolio-backup-20261015-121500-ui-1a2b3c4d/librefolio-backup-20261015-121500.zip
```

`backups/.jobs/` ne contient qu'une sauvegarde en cours ou une sauvegarde échouée, supprimée au bout d'une heure.

**Où les voir** : **Paramètres › Administration › Sauvegarde**, sous *Sauvegardes sur ce serveur*, ou **Fichiers › Sauvegardes**, la même liste ; administrateurs uniquement. **Actualiser**, en haut de la liste, la relit : une sauvegarde créée depuis la ligne de commande n'apparaît qu'à ce moment-là. Pour chaque sauvegarde :

- 📅 date et heure de création, et origine (**Créée depuis**) : **Application**, **Ligne de commande** ou, sur une instance exploitée par un hébergeur, **Panneau d'hébergement** ;
- 🔐 type : en clair, avec mot de passe ([sécurisée](#secure)) ou [scellée](backup_sealed.md#sealed) ;
- 📏 taille et SHA-256 : cliquez pour copier la somme de contrôle complète et la comparer à celle du fichier téléchargé ;
- 📦 **Une fois restaurée** : l'espace occupé par son contenu une fois restauré, non compressé, c'est-à-dire ce que prendra une restauration ; pointez dessus pour voir ses parties : la base de données, les fichiers téléversés, les rapports de courtier et les autres fichiers. Une sauvegarde sans cette information affiche « — » ;
- ⬇️ **Télécharger** et 🗑️ **Supprimer**, qui retire la sauvegarde du serveur aussitôt.

!!! warning "💽 Téléchargez-la et conservez-la ailleurs"

    Une sauvegarde qui reste sur le même disque que vos données n'est pas une vraie sauvegarde : quand le disque est perdu, les données et leurs sauvegardes disparaissent ensemble. Téléchargez l'archive et conservez-la sur un autre disque, un NAS ou hors site ([Conserver des copies hors du serveur](#keep-copies)).

??? info "Données d'une version précédente"

    Les fichiers `librefolio-backup-*.zip` isolés dans `backups/`, laissés par une version antérieure, ne figurent pas dans la liste et LibreFolio ne les supprime jamais : supprimez-les vous-même lorsque vous n'en avez plus besoin.

### 🧹 Nettoyage automatique {: #backup-cleanup }

**Dans le panneau replié Nettoyage automatique**, dans la section **Sauvegardes sur ce serveur** de **Paramètres › Administration › Sauvegarde** ou de **Fichiers › Sauvegardes**, vous définissez deux limites, toutes deux facultatives :

| Limite | Ce qu'elle fait | Désactivée |
| --- | --- | --- |
| **Limite d'espace total (Mo)** | Lorsque les sauvegardes conservées pèsent plus, les plus anciennes sont supprimées jusqu'à ce que le reste tienne | `0` |
| **Conserver les sauvegardes (jours)** | Une sauvegarde plus ancienne est supprimée | `0` |

- 🛡️ **La dernière sauvegarde est toujours conservée**, quelles que soient les limites.
- ⏰ Le nettoyage s'exécute après chaque sauvegarde et au démarrage de LibreFolio, au plus une fois par heure : une modification enregistrée s'applique dans l'heure.
- 🏠 **Auto-hébergé :** les deux limites sont désactivées tant que vous ne les définissez pas.
- 🔍 Seules les sauvegardes de la liste sont nettoyées : jamais les anciennes archives isolées dans `backups/`, une sauvegarde en cours ou une sauvegarde échouée.
- ⌨️ Les sauvegardes de la ligne de commande restent au même endroit et suivent les mêmes limites : [Où restent les sauvegardes](cli_backup.md#backup-kept).

### 📊 La barre d'occupation de l'espace {: #space-used }

**Dans Fichiers**, au-dessus des onglets, les administrateurs voient la barre **Espace utilisé** : la place occupée par votre instance. Elle se met à jour avec **Actualiser** et chaque fois que la liste des sauvegardes conservées change. La légende donne la taille de chaque partie :

| Partie | Ce qu'elle compte |
| --- | --- |
| **Base de données** | La base de données et les fichiers qu'elle conserve à côté |
| **Fichiers téléversés** | Les fichiers téléversés dans l'application, comme ceux de la page **Fichiers** |
| **Rapports de courtier** | Les relevés téléversés pour importer des transactions |
| **Sauvegardes** | Tout ce qui se trouve dans `backups/` : les [sauvegardes conservées sur le serveur](#kept-backups), une sauvegarde en cours et une sauvegarde échouée |
| **Restauration en cours** | Une [restauration](#restore) non terminée ou pas encore abandonnée : l'archive téléversée et sa version décompressée |
| **Autres fichiers LibreFolio** | Le reste du répertoire de données : journaux, état et similaires |

Trois apparences de la barre :

| Situation | La barre | La ligne en dessous |
| --- | --- | --- |
| 💽 **Aucune limite** (valeur par défaut en auto-hébergé) | Tout le disque des données : les parties de LibreFolio en couleur, **Autres sur le disque** en gris, **Libre** vide | La part du disque utilisée par LibreFolio |
| 📏 **Avec une limite** | La limite, remplie à hauteur des données | *utilisé sur la limite* |
| 📁 **Aucune limite et disque inconnu** (LibreFolio ne peut pas l'interroger) | Le dossier de LibreFolio seul, réparti entre ses parties, sans espace libre | — |

**Définissez la limite** dans **Fichiers › Avancé** (panneau replié sous la barre), champ **Espace total LibreFolio (Mo)** : un nombre entier de mégaoctets, `0` pour aucune limite, puis **Enregistrer** ; une notification verte confirme. C'est l'espace maximal que LibreFolio peut occuper au total. Le même champ se trouve dans **Paramètres › Administration › [Paramètres globaux](settings.md)**, catégorie **Mémoire** : l'un ou l'autre emplacement la modifie.

- 🚧 **Au-delà de la limite**, LibreFolio refuse ce qui ajouterait des données : un fichier téléversé, un rapport de courtier, une sauvegarde lancée manuellement (après avoir tenté le [nettoyage automatique](#backup-cleanup)) et une [restauration](#restore) dont le résultat la dépasserait. Le message indique à quelle valeur augmenter l'espace total et, si le disque manque de place, combien d'espace libre supplémentaire il faut. Ne sont jamais bloqués : les transactions, les cours et la base de données, les sauvegardes d'un panneau d'hébergement et de la ligne de commande (le nettoyage les suit) et une restauration déjà confirmée. La limite ne supprime rien d'elle-même.
- ⚠️ La barre avertit que la limite est dépassée et suggère de supprimer des sauvegardes ou des fichiers, ou d'augmenter la limite. Elle représente alors vos données, afin qu'aucune partie ne soit omise : un repère *Limite 20 Mo* montre où tombe la limite, les lignes rouges après lui indiquent de combien vous la dépassez.
- 💬 **Un refus est signalé là où vous êtes** : dans la fenêtre de téléversement ou d'import, ou sur la carte de sauvegarde. Un administrateur trouve **Ouvrir les paramètres**, qui ouvre **Paramètres › Administration › Paramètres globaux** avec la ligne **Espace total LibreFolio (Mo)** visible et mise en évidence : déverrouillez l'onglet pour la modifier ; un utilisateur lit combien d'espace libérer, ou à qui demander. Avec une limite définie par l'hébergeur de l'instance, le message indique de s'adresser à lui.
- 🔒 **Définie dans la configuration du serveur** : avec `LIBREFOLIO_STORAGE_LIMIT_MB` dans l'environnement, sa valeur constitue la limite, le champ est en lecture seule, ici comme dans Paramètres globaux, et une note indique qu'elle est définie par l'hébergeur de l'instance ([Variables d'environnement](configuration/index.md)). Une valeur qui n'est pas un nombre entier est ignorée et le champ fonctionne comme ci-dessus.
- 🧹 **Le nettoyage et la barre travaillent ensemble.** En général, les sauvegardes grossissent : le [nettoyage automatique](#backup-cleanup) les maintient sous contrôle, et chaque sauvegarde supprimée dans **Paramètres › Administration › Sauvegarde** ou dans **Fichiers › Sauvegardes** raccourcit **Sauvegardes** dans la barre. Près de la limite, commencez par là.

### 🗄️ Conserver des copies hors du serveur {: #keep-copies }

`backups/` se trouve dans le répertoire de données, sur le même disque : une sauvegarde qui y reste ne survit pas à la perte du disque. Une archive téléchargée depuis Paramètres est déjà hors du serveur. Depuis la ligne de commande, écrivez les archives sur un autre disque, un NAS ou hors site avec `--output`, selon un calendrier.

**Dans la `crontab` de l'utilisateur qui exécute LibreFolio** (`crontab -e`), installation sur l'hôte, chaque nuit à 03:30 :

```text
30 3 * * * cd /path/to/LibreFolio && pipenv run ./dev.py backup create --output /mnt/nas/librefolio/
```

**Avec Docker**, ajoutez `-T` (cron ne donne pas de terminal à la commande). L'archive arrive dans un dossier qui lui est propre dans `LibreFolio-data/backups/`, où le [nettoyage automatique](#backup-cleanup), une fois configuré, empêche le disque de se remplir : copiez-la ailleurs avec votre outil habituel.

```text
30 3 * * * cd /path/to/librefolio && docker compose exec -T librefolio python dev.py backup create
```

**Archives [sécurisées](#secure)** : ajoutez `--password-file` avec un fichier contenant le mot de passe (cron n'a pas de terminal pour le demander). Avec Docker, le secret de l'exemple ci-dessus :

```text
30 3 * * * cd /path/to/librefolio && docker compose exec -T librefolio python dev.py backup create --password-file /run/secrets/backup_password
```

- 📁 Le dossier de `--output` doit exister au moment où la commande s'exécute : montez d'abord le NAS. Un chemin qui ne correspond pas à un dossier existant devient le nom de l'archive.
- 🔢 La commande affiche ce qu'elle a fait et se termine avec le code `1` lorsque l'archive n'est pas à l'emplacement demandé : conservez la sortie, ou demandez à cron de vous l'envoyer par e-mail.
- 🧭 cron dispose d'un `PATH` court : s'il ne trouve pas `pipenv` ou `docker`, écrivez le chemin complet (`command -v pipenv` l'affiche).
- 🗑️ LibreFolio ne supprime aucune de ces archives : retirez vous-même les anciennes. Conservez-en plusieurs, et la dernière créée avant chaque mise à jour.
- 🔑 Conservez aussi une copie de `.env`, aussi privée que les archives : aucune archive ne la contient. Et une copie de `secrets/`, sauf si vos archives sont sécurisées : une archive en clair ou [scellée](backup_sealed.md#sealed) laisse la clé d'instance de côté ([Ce qui suit](#what-follows)).
- 🔏 Des archives nocturnes que le serveur lui-même ne peut pas ouvrir, sans fichier de mot de passe sur son disque : [Chaque nuit avec cron](backup_sealed.md#sealed-cron), dans Sauvegardes scellées.

### 🧰 Sauvegardes avec restic ou Backrest {: #restic }

LibreFolio écrit l'archive ; un outil de sauvegarde l'emporte hors site et en conserve un historique. [restic](https://restic.net/) copie un dossier vers S3, Backblaze B2, SFTP et d'autres, de manière chiffrée, et oublie les anciennes copies selon une règle de votre choix. [Backrest](https://github.com/garethgeorge/backrest) est une interface web pour restic, avec son propre planificateur. LibreFolio n'a besoin ni de l'un ni de l'autre : ils ne font que lire le dossier de ses archives.

Recette nocturne, installation sur l'hôte. **Dans un fichier privé** (`chmod 600`), les variables de restic :

```bash
# /etc/librefolio-restic.env: where the copies go, and the file with restic's password
RESTIC_REPOSITORY=sftp:backup@nas.example:/srv/restic/librefolio
RESTIC_PASSWORD_FILE=/root/.restic-librefolio-password
```

**Dans la `crontab`** :

```text
30 3 * * * cd /path/to/LibreFolio && pipenv run ./dev.py backup create --output /var/backups/librefolio/ && . /etc/librefolio-restic.env && restic backup /var/backups/librefolio/ && restic forget --keep-daily 7 --keep-weekly 4 --prune && find /var/backups/librefolio/ -name 'librefolio-backup-*' -mtime +2 -delete
```

La ligne crée l'archive, envoie le dossier, conserve sept copies quotidiennes et quatre hebdomadaires dans le dépôt et supprime les archives locales de plus de deux jours. Avec Docker, créez l'archive avec la commande de [Conserver des copies hors du serveur](#keep-copies) et indiquez à restic le dossier de l'hôte `LibreFolio-data/backups/`. Avec Backrest, ajoutez un plan sur ce dossier, avec sa planification et sa rétention, et laissez `backup create` dans cron.

- 🔐 **Le mot de passe de restic est une clé pour toutes vos données** : quiconque le détient lit chaque copie. Aussi privé que le mot de passe d'une [sauvegarde sécurisée](#secure), avec une copie ailleurs : perdu, le dépôt ne peut plus être lu.
- 🔑 **Aucune clé publique.** restic utilise son mot de passe pour écrire comme pour lire : le serveur qui envoie les copies peut aussi les lire. Si cela pose problème, envoyez des [sauvegardes scellées](backup_sealed.md#sealed) (`--sealed`) : seule votre clé privée les ouvre, ni le serveur ni le mot de passe de restic. Les [sauvegardes sécurisées](#secure) (`--password-file`) fonctionnent aussi, mais leur mot de passe réside dans un fichier sur le même serveur.
- 📦 **Peu de déduplication possible.** Chaque archive est compressée, une archive sécurisée est chiffrée : restic stocke chaque archive presque intégralement. Prévoyez l'espace du dépôt pour les copies que vous conservez.
- 🧪 **Essayez une restauration avant d'en avoir besoin.** `restic restore latest --target /tmp/librefolio-check`, puis vérifiez l'archive avec [`backup restore --dry-run`](#check).

---

## 🔐 Sauvegardes sécurisées {: #secure }

Une sauvegarde sécurisée est l'archive d'une sauvegarde en clair, chiffrée avec un mot de passe de votre choix, dans un fichier propre à LibreFolio : `.lfbk`. Vous la créez depuis [Paramètres › Administration › Sauvegarde](#settings-backup) ou avec `backup create --encrypt` sur la [ligne de commande](#command-line) ; toutes les vérifications et restaurations de cette page l'acceptent, à condition de fournir son mot de passe.

- 🛡️ **Elle protège le fichier au repos.** Disque perdu, ordinateur volé, copie sur un cloud ou un NAS : sans le mot de passe, rien ne peut être lu, ni les données ni les noms des fichiers. Un fichier modifié ou tronqué est détecté à l'ouverture et refusé.
- 👁️ **Elle ne protège pas contre quiconque connaît le mot de passe** : cette personne lit tout, les données de chaque utilisateur et les clés des fournisseurs de données. Ne le communiquez qu'à ceux qui peuvent restaurer la sauvegarde, jamais avec le fichier.
- 🗝️ **Elle transporte la clé d'instance**, si LibreFolio l'a générée (`secrets/instance.key`) : les clés enregistrées des fournisseurs de données voyagent avec la sauvegarde, et la restauration les rechiffre avec la clé de l'installation qui la reçoit, laquelle conserve la sienne. Une clé que vous avez définie vous-même (`LIBREFOLIO_INSTANCE_KEY`, `LIBREFOLIO_INSTANCE_KEY_FILE`) ne sort jamais.
- 🆘 **Un mot de passe perdu ne peut pas être récupéré.** LibreFolio n'en conserve aucune copie, et rien d'autre n'ouvre le fichier.
- ⏳ **Difficile à deviner.** La clé du fichier est dérivée du mot de passe par scrypt : 32 Mio de mémoire et environ un dixième de seconde par essai, rien pour une sauvegarde, lent pour qui essaie les mots de passe les uns après les autres. D'où les règles : au moins 12 caractères, une lettre majuscule, une lettre minuscule, un chiffre et un symbole.
- 💽 **Sur le serveur, pendant sa création,** l'archive en clair est écrite d'abord, dans le dossier de travail de la sauvegarde à l'intérieur de `backups/`, que seul l'utilisateur du serveur peut ouvrir ; elle est supprimée dès que le `.lfbk` est écrit, ainsi qu'en cas d'échec de la sauvegarde. Après une interruption brutale (coupure de courant, `kill -9`), le prochain démarrage de LibreFolio supprime ce qui est resté en clair, et la sauvegarde doit être refaite. Une vérification déchiffre la sauvegarde de la même manière : [Vérifier une sauvegarde](#check).

La conception, pour les développeurs : [Sauvegardes sécurisées (`.lfbk`)](../developer/architecture/security/secure-backups.md#secure-backups).

---

## 🔎 Vérifier une sauvegarde {: #check }

Deux commandes vérifient une archive sans rien modifier. **Dans le terminal du serveur**, à l'intérieur du conteneur avec Docker : une archive dans `LibreFolio-data/backups/` se trouve là dans `/app/backend/data/prod-docker/backups/`, et une sauvegarde [conservée](#kept-backups) se trouve dans son propre dossier, par exemple `/app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/`.

```bash
# Is the archive whole, and what does it hold?
docker compose exec librefolio python dev.py backup inspect /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip

# Can this installation restore it? A restore tried on a copy
docker compose exec librefolio python dev.py backup restore /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip --dry-run

# A secure backup: the same commands ask its password first
docker compose exec librefolio python dev.py backup inspect /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.lfbk
```

Installation sur l'hôte : `pipenv run ./dev.py backup …` avec le chemin de l'archive sur l'hôte.

| | `backup inspect` | `backup restore --dry-run` |
| --- | --- | --- |
| Elle répond | Si l'archive est intacte : taille et SHA-256 de chaque entrée, comparés au manifeste | Si cette installation peut la restaurer : archive décompressée dans une copie, mise à jour et vérifiée |
| Elle affiche | Qui a créé l'archive et quand, la révision de la base de données, les lignes et les tables, les fichiers, la présence ou non de la clé d'instance | La même chose, plus : les migrations qu'une restauration appliquerait, les totaux du grand livre de la copie comparés à ceux de l'archive, les clés de fournisseur rechiffrées avec la clé de cette installation ou à saisir à nouveau, les administrateurs avec lesquels vous vous connecteriez |
| Elle nécessite | N'importe quel LibreFolio, serveur en marche ou arrêté ; aucun répertoire de données, sauf pour une sauvegarde sécurisée, qu'elle y déchiffre | L'installation qui recevrait l'archive (le serveur peut continuer de fonctionner) et de l'espace libre dans son répertoire de données : archive décompressée + deux fois sa base de données + 64 Mo |
| Elle se termine par | `✅ Every entry matches the manifest` | `✅ The archive can be restored. Dry run: the instance was left as it is, and the copy removed.` |

- 🔐 **Sauvegarde sécurisée** (`.lfbk`) : les deux demandent d'abord le mot de passe, au terminal ou avec `--password-file FILE` / `--password-stdin`, comme `backup create`. Elles la déchiffrent dans un dossier privé du répertoire de données, que seul l'utilisateur du serveur peut ouvrir, et suppriment l'archive déchiffrée à la fin : il faut aussi de la place pour cela, environ la taille du `.lfbk`. Après une interruption brutale (coupure de courant, `kill -9`), le prochain démarrage de LibreFolio supprime ce qui est resté en clair : l'archive de `--dry-run` aussitôt, le dossier de `inspect` au bout d'une heure, que le prochain `inspect` supprime aussi. Le rapport ajoute `Secure backup: decrypted with its password`. Mot de passe incorrect : `❌ The password does not open this backup (wrong_password)`. Un `.zip` ignore les deux options.
- 🗝️ `--dry-run` indique ce qu'il advient des clés enregistrées des fournisseurs de données, pour toute archive : `Saved provider keys: 2 re-encrypted with this instance's key` si la sauvegarde transporte la clé qui les a chiffrées, `⚠️ 1 saved provider key cannot be read with this instance's key: enter it again after the restore` pour celles qu'elle ne peut pas lire ([Ce qui suit](#what-follows)).
- 🔁 Exécutez `inspect` de temps en temps sur les copies que vous conservez, et `--dry-run` avant un déplacement, sur l'installation qui recevra l'archive.
- 🖱️ **Restaurer une archive**, dans Paramètres › Administration › Sauvegarde, exécute la même vérification que `--dry-run` sur une archive provenant de votre ordinateur : lisez le rapport, puis **Abandonner cette archive**, et rien ne change ([Restaurer depuis Paramètres › Administration › Sauvegarde](#restore-settings)).
- ❌ Un refus se termine par un code entre parenthèses : [Quand quelque chose ne va pas](backup_moving.md#troubleshooting). Listes complètes dans « Vérifier une archive » et [Essayer une restauration sur une copie](cli_backup.md#backup-restore-dry-run), dans Outils d’administration en ligne de commande : sauvegardes.

---

## ♻️ Restaurer sur cette installation {: #restore }

Une restauration remplace les données de l'installation par celles de l'archive : base de données et fichiers, pour chaque utilisateur. Deux moyens, qui vérifient d'abord l'archive sur une copie et ne changent rien avant votre confirmation ; le prochain démarrage de LibreFolio applique la restauration :

| Où | Qui | Après confirmation |
| --- | --- | --- |
| **Paramètres › Administration › Sauvegarde**, dans l'application | Administrateurs | LibreFolio s'arrête aussitôt, pour ce démarrage |
| **Terminal sur le serveur** : `backup restore` | Quiconque a accès au serveur | Vous le redémarrez quand cela vous convient |

Sur une instance hébergée par quelqu'un d'autre, la ligne de commande se trouve sur son serveur : utilisez Paramètres › Administration › Sauvegarde, ou demandez-lui.

### 🖱️ Restaurer depuis Paramètres › Administration › Sauvegarde {: #restore-settings }

1. **Choisissez l'archive.** Dans **Paramètres › Administration › Sauvegarde**, sous **Sauvegarder l'instance**, la carte **Restaurer une archive** vous rappelle qu'une restauration remplace les données de chaque utilisateur : si vous risquez de vouloir les récupérer, [créez d'abord une sauvegarde](#settings-backup). **Choisir une archive…** → un `.zip` ou un `.lfbk` sécurisé créé par LibreFolio, ici ou ailleurs. La fenêtre **Restaurer une archive** s'ouvre, et les étapes suivantes s'y déroulent : un `.zip` est envoyé au serveur aussitôt, avec une barre de progression : **Arrêter l'envoi** l'interrompt, rien n'est conservé.

    **Ou reprenez une sauvegarde conservée par le serveur** : **Restaurer** sur sa ligne dans la liste des [sauvegardes conservées sur le serveur](#kept-backups), ici ou dans **Fichiers › Sauvegardes**, ouvre la fenêtre **Restaurer une sauvegarde**, sans autre confirmation : le serveur prend cette sauvegarde comme archive, sans téléchargement ni téléversement, et les étapes suivantes, rapport inclus, se déroulent dans cette fenêtre. Fermez-la, ou choisissez **Je déciderai plus tard** dans le rapport : la vérification attend sur la carte **Restaurer une archive**, avec **Reprendre** et **Abandonner**. Une sauvegarde scellée d'un panneau d'hébergement ne s'ouvre qu'avec la clé privée de ses destinataires : elle n'est pas restaurée ici.

2. **Saisissez le mot de passe**, pour une sauvegarde sécurisée : la fenêtre le demande avant d'envoyer quoi que ce soit (*Sauvegarde sécurisée : saisissez le mot de passe avec lequel elle a été créée.*). Remplissez **Mot de passe de la sauvegarde** et cliquez sur **Vérifier la sauvegarde** : l'archive est envoyée, et le mot de passe accompagne la requête qui lance la vérification, laquelle l'essaie aussitôt. Mot de passe incorrect → *Mot de passe incorrect, ou le fichier a été modifié : saisissez à nouveau le mot de passe.* ; l'archive reste sur le serveur et la tentative suivante ne la renvoie pas. **Annuler** oublie le fichier.
3. **Laissez la vérification se dérouler.** Le serveur vérifie l'archive sur une copie, comme le fait `backup restore --dry-run` ([Vérifier une sauvegarde](#check)) : *Déchiffrement de la sauvegarde* (sécurisée uniquement), *Vérification de l'archive*, *Décompression sur une copie*, *Mise à jour de la base de données de la copie*, *Vérification de la copie*. Rien ne change avant votre confirmation. **Arrêter la vérification** l'abandonne (une vérification encore en cours est abandonnée dès qu'elle se termine).
4. **Lisez le rapport**, dans la fenêtre **Ce que cette restauration ferait** : la fermer conserve la vérification pour plus tard, comme le fait **Je déciderai plus tard**. Fermer la fenêtre pendant la vérification la conserve aussi : la vérification continue, et **Reprendre** la suit à nouveau. Ce qu'il indique : ci-dessous.
5. **Saisissez le mot.** La fenêtre affiche un vrai mot, choisi au hasard, de 6 à 10 lettres dans la langue de l'interface. Saisissez-le à la main dans le champ ci-dessous : le champ refuse le texte collé ou déposé. Le mot protège d'un clic hâtif, pas d'un administrateur : l'API et la ligne de commande s'en passent. Pour une archive qui ne peut pas être restaurée, ni le mot ni **Restaurer et redémarrer** n'apparaissent : seul le bouton qui l'abandonne est présent.
6. **Restaurer et redémarrer.** Cela confirme la restauration et arrête LibreFolio aussitôt, pour tout le monde. Une fenêtre recouvre la page, **LibreFolio redémarre** : *Son démarrage applique la restauration. Cette page attend son retour.* LibreFolio ne redémarre pas tout seul : ce qui le supervise le fait ([Qui redémarre LibreFolio](#supervisors)), et ce démarrage applique la restauration ([Ce que fait le prochain démarrage](#next-start)).

#### 📋 Ce que dit le rapport

- qui a créé l'archive, avec quelle version de LibreFolio et quand ;
- la base de données : à la version de ce LibreFolio, ou amenée à cette version sur la copie, avec les migrations listées et les corrections appliquées à la copie ;
- les fichiers et leur taille, la taille de la base de données et les tables dont la mise à jour a modifié les lignes ; et une barre de ce que contient la sauvegarde : la base de données, les fichiers téléversés, les rapports de courtier et les autres fichiers ;
- si la sauvegarde transporte la clé de l'instance dont elle provient : dans tous les cas, ce LibreFolio conserve la sienne ;
- les clés enregistrées des fournisseurs de données : combien sont rechiffrées avec la clé de ce LibreFolio (*2 clés enregistrées de fournisseurs de données sont rechiffrées avec la clé de cette instance.*) et combien sont illisibles, à saisir à nouveau après la restauration (*1 clé enregistrée d'un fournisseur de données ne peut pas être lue avec la clé de cette instance : saisissez-la à nouveau après la restauration.*) ([Ce qui suit](#what-follows)) ;
- les totaux du grand livre : identiques à ceux du moment où la sauvegarde a été créée, différents sur les lignes listées ([comment les lire](backup_moving.md#check-refused)), non enregistrés, enregistrés par une autre version de la méthode ou illisibles ;
- les administrateurs de la sauvegarde, avec *Après la restauration, vous vous connectez avec l'un d'eux, avec le mot de passe de l'époque ; toutes les sessions ouvertes maintenant prennent fin.*
- *Les invitations et les liens envoyés avant la restauration auront expiré : renvoyez-les si nécessaire.*
- chaque administrateur avec l'image de son compte dans la sauvegarde, et **Vérifiez un mot de passe avant de restaurer** : choisissez-en un dans **Administrateur de la sauvegarde**, saisissez **Son mot de passe** et cliquez sur **Vérifier**. Réponse : *Avec ce mot de passe, vous vous connecterez après la restauration.*, ou *Ce n'est pas son mot de passe.* Le mot de passe est uniquement comparé à celui de la sauvegarde : jamais stocké, écrit dans le journal ni renvoyé ;
- les avertissements, qui permettent de continuer, et les blocages, qui interdisent la restauration : une sauvegarde sans administrateur actif, et une restauration qui dépasserait la [limite d'espace](#space-used), avec la taille à laquelle porter la limite ; une telle vérification rend son espace aussitôt, et le rapport reste à l'écran jusqu'à ce que vous le fermiez ;
- jusqu'à quand l'archive téléversée est conservée : 24 heures après la vérification.

Sous le rapport : **Abandonner cette archive** abandonne la vérification et sa copie, rien n'est restauré. **Je déciderai plus tard** ferme la fenêtre et conserve la vérification : la carte **Restaurer une archive** affiche *Une restauration attend votre décision jusqu'à …*, avec **Reprendre**, qui ouvre à nouveau le même rapport, et **Abandonner**, depuis n'importe quel onglet ou appareil d'un administrateur.

#### 🏁 Comment cela s'est passé

Lorsque LibreFolio répond de nouveau, la page affiche le résultat :

| Résultat | Ce que vous voyez | Ce qu'il faut faire |
| --- | --- | --- |
| ✅ **Cela a fonctionné** | La page de connexion, sans message : toutes les sessions ont pris fin. Une restauration réussie ne laisse aucune ligne sur la carte | Connectez-vous avec un administrateur de la sauvegarde, avec le mot de passe qu'il avait au moment de la création de la sauvegarde : la première page affiche les données restaurées |
| ↩️ **Elle n'a pas abouti** | **La restauration n'a pas abouti**, avec la raison. *Les données sont telles qu'elles étaient avant : …* = annulée, la carte indique quand et pourquoi. *LibreFolio a redémarré, mais la restauration n'a pas été appliquée.* = un démarrage l'a laissée en attente, pour la raison qui suit | **Retour à Sauvegarde** revient à la carte (après la page de connexion si le redémarrage a mis fin à votre session, ou à la page de blocage sur une instance bloquée entre-temps). Ensuite [Ce que dit Paramètres › Administration › Sauvegarde](backup_moving.md#restore-settings-problems) |
| ⏳ **Cela prend du temps** | Après une minute sans le serveur : *LibreFolio n'est pas encore revenu. Si rien ne le redémarre tout seul, redémarrez-le vous-même : la restauration est appliquée à ce démarrage.* Si LibreFolio ne s'arrête pas du tout, après une minute : *LibreFolio ne s'est pas arrêté. S'il ne redémarre pas tout seul, redémarrez-le vous-même : la restauration est appliquée à ce démarrage.*, avec **Retour à Sauvegarde** | [Ce que dit Paramètres › Administration › Sauvegarde](backup_moving.md#restore-settings-problems) |

La page lit le résultat grâce à un ticket à usage unique reçu de la requête de redémarrage, valable une heure et conservé uniquement dans la mémoire de l'onglet : aucune session n'est nécessaire. Sans le ticket (page rechargée, plus d'une heure d'attente, redémarrage depuis la ligne de commande plutôt qu'ici), la page se fie à sa session : sans `JWT_SECRET`, qui déconnecte tout le monde à chaque démarrage ([Maintenir les utilisateurs connectés après un redémarrage](index.md#session-persistence)), elle va à la page de connexion quel que soit le résultat, et **Paramètres › Administration › Sauvegarde** indique, une fois connecté, si la restauration a abouti.

#### ⏳ Une restauration en attente

Une restauration confirmée mais pas encore appliquée prend la place de **Choisir une archive…** : une restauration confirmée depuis la ligne de commande, ou ici lorsque LibreFolio ne s'est pas arrêté ou qu'un démarrage l'a laissée en attente. La carte indique **Une restauration attend le prochain démarrage de LibreFolio**, avec la sauvegarde, qui l'a confirmée (`cli` depuis la ligne de commande) et quand, la raison si un démarrage l'a laissée en attente, et *Le redémarrage arrête LibreFolio pour tout le monde ; son prochain démarrage applique la restauration et met fin à toutes les sessions.*

| Bouton | Ce qu'il fait |
| --- | --- |
| **Redémarrer maintenant et restaurer** | Arrête LibreFolio, comme le fait **Restaurer et redémarrer** ; la page attend de la même manière |
| **Annuler la restauration** | L'abandonne avec sa copie vérifiée, comme le fait `backup pending --cancel` : les données restent telles quelles |

Pendant qu'un démarrage applique la restauration, la carte indique *Un démarrage de LibreFolio applique la restauration.*

Bon à savoir :

- 👑 Seuls les administrateurs disposent de l'onglet. Une restauration à la fois : une seule archive est vérifiée à la fois, quel que soit l'endroit où la vérification a commencé, ici, dans un autre onglet ou sur la ligne de commande (*Une autre archive est en cours de vérification : réessayez lorsqu'elle sera terminée.*).
- 📏 Si l'installation limite la taille des archives (`LIBREFOLIO_BACKUP_MAX_UPLOAD_MB`, aucune par défaut), la carte l'indique (*Archives jusqu'à 500 Mo.*) et refuse un fichier plus volumineux avant tout envoi : [La limite de taille d'envoi d'une restauration](#restore-upload-limit).
- 💽 Le disque du répertoire de données doit disposer de place pour l'archive, pour sa copie pendant la vérification et, pour une sauvegarde sécurisée, pour l'archive déchiffrée : de combien, dans [Vérifier une sauvegarde](#check).
- 📦 Pendant la vérification, l'archive occupe sa taille sur le serveur, que la carte indique pendant son téléversement, plus sa version décompressée ; les deux comptent dans la limite d'espace jusqu'à ce que la restauration se termine ou soit abandonnée.
- 🔑 Le mot de passe d'une sauvegarde sécurisée n'est envoyé au serveur qu'avec la requête qui lance la vérification, laquelle l'essaie aussitôt : jamais stocké, écrit dans le journal ni renvoyé. Le champ se vide dès que vous l'envoyez.
- 🔄 Après un rechargement, la page continue de suivre la vérification et le rapport, et tout autre onglet ou appareil d'un administrateur les reprend depuis l'onglet Sauvegarde. L'archive téléversée est conservée 24 heures : passé ce délai, la confirmation répond *La vérification est trop ancienne : vérifiez à nouveau l'archive.*
- 🚪 La restauration met fin à toutes les sessions, chacun se reconnecte avec un compte de la sauvegarde, et les liens envoyés auparavant cessent de fonctionner : [Ce que fait le prochain démarrage](#next-start).
- ❌ Un téléversement, une vérification ou une confirmation refusés, ou un serveur qui ne répond pas, s'affichent sur la carte avec la raison. **Réessayer** relit l'état de la restauration ; pour renvoyer une archive, **Choisir une archive…**. La vérification refuse les mêmes archives que la ligne de commande : [La vérification refuse l'archive](backup_moving.md#check-refused).
- 🖥️ Si rien ne redémarre LibreFolio, comme une installation sur l'hôte démarrée à la main, [démarrez le serveur](cli_tools.md#start-the-server) vous-même une fois qu'il s'est arrêté : la page l'attend.

### 📤 La limite de taille d'envoi d'une restauration {: #restore-upload-limit }

Un administrateur téléverse l'archive depuis Paramètres › Administration › Sauvegarde ([Restaurer depuis Paramètres › Administration › Sauvegarde](backup_restore.md#restore-settings)), via `PUT /api/v1/backup/restore/upload`, et l'instance la vérifie sur une copie, comme le fait `backup restore --dry-run` sur la [ligne de commande](cli_backup.md#backup-restore-dry-run). Deux variables limitent sa taille maximale.

**`LIBREFOLIO_BACKUP_MAX_UPLOAD_MB`** limite l'archive telle qu'elle est envoyée, compressée :

| Valeur | Archive la plus volumineuse acceptée |
| --- | --- |
| Non définie, ou vide | Aucune limite |
| `0` | Aucune limite |
| Un nombre entier, tel que `2048` | Ce nombre de mégaoctets, de 1024 × 1024 octets chacun |

1. **Dans `.env`**, ou dans l'environnement du conteneur :

    ```bash
    LIBREFOLIO_BACKUP_MAX_UPLOAD_MB=2048
    ```

2. Redémarrez LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`.
3. **Dans la configuration du proxy** en amont de LibreFolio, laissez passer au moins autant : Nginx avec `client_max_body_size`, dont la valeur par défaut n'est que de 1 Mo (`client_max_body_size 2048m;` correspond à l'exemple), et votre CDN, s'il limite la taille d'une requête.

La limite en vigueur se lit dans `upload_limit_mb` de `GET /api/v1/backup/restore/status` : `0` pour aucune limite, `null` pour une valeur illisible. Paramètres › Administration › Sauvegarde l'affiche sur la carte de restauration (*Archives jusqu'à 500 Mo.*) et refuse un fichier plus volumineux avant de l'envoyer.

| Le téléversement répond | Code | Quand |
| --- | --- | --- |
| `413` | `backup_too_large`, avec la limite dans `limit_mb` | Archive au-delà de la limite : avant d'écrire quoi que ce soit si la requête annonce sa taille, sinon dès que le téléversement dépasse la limite. Rien n'est conservé |
| `413` sans `backup_too_large` | — | Il provient du proxy, pas de LibreFolio |
| `503` | `backup_upload_unavailable` | Valeur qui n'est pas un nombre entier (`500MB`, `-1`) : le serveur ne s'arrête pas, mais le journal de démarrage contient déjà `LIBREFOLIO_BACKUP_MAX_UPLOAD_MB cannot be used: …` (`check` vaut `backup.upload_limit`) et chaque téléversement ajoute au journal une erreur qui nomme la variable : `The upload limit of a restore cannot be read` |
| `507` | `backup_no_space` | Le disque du répertoire de données n'a pas de place pour l'archive et, pendant la vérification, pour sa copie décompressée (de combien : [Essayer une restauration sur une copie](cli_backup.md#backup-restore-dry-run)) ; également lorsque le disque ne se déclare plein qu'à la fin du fichier, comme peuvent le faire un système de fichiers réseau ou un quota. La vérification a son propre code, `no_space` : `507` si elle ne peut même pas démarrer, refus de l'archive une fois lancée |
| `500` | `backup_upload_failed` | Le téléversement ne peut pas être écrit pour une autre raison ; le journal en contient la cause |

**`LIBREFOLIO_BACKUP_MAX_RESTORE_MB`** limite la taille décompressée, d'après les tailles déclarées dans le manifeste, avant que la vérification ne décompresse quoi que ce soit : un zip peut se décompresser en bien plus que sa taille, sur le disque du répertoire de données.

| Valeur | Taille décompressée maximale d'une archive |
| --- | --- |
| Non définie, ou vide | Aucune limite |
| `0` | Aucune limite |
| Un nombre entier, tel que `16384` | Ce nombre de mégaoctets, de 1024 × 1024 octets chacun |

- Une archive au-delà de la limite est refusée avant toute décompression : la vérification échoue avec le code `unpacked_too_large`, rien de la copie ne subsiste. Une archive sécurisée est d'abord déchiffrée (environ sa taille), puis mesurée de la même manière.
- Une valeur que vous définissez l'emporte toujours, `0` compris. `backup restore` sur la ligne de commande suit la même limite ; la personne qui exécute le serveur la lève pour une commande avec `LIBREFOLIO_BACKUP_MAX_RESTORE_MB=0` placé devant ([Essayer une restauration sur une copie](cli_backup.md#backup-restore-dry-run)).
- Une valeur qui n'est pas un nombre entier n'arrête pas le serveur : le journal de démarrage contient déjà `LIBREFOLIO_BACKUP_MAX_RESTORE_MB cannot be used: …` (`check` vaut `backup.restore_limit`), puis chaque vérification, `POST /api/v1/backup/restore/stage`, répond `503` avec le code `backup_restore_unavailable`, l'archive est conservée et le journal contient une erreur.

### ⌨️ Restaurer depuis la ligne de commande {: #restore-command }

**Dans le terminal du serveur**, là où LibreFolio s'exécute : dans le conteneur avec Docker.

```bash
# 1. Check the archive on a copy, read the report, then type "restore" to confirm
docker compose exec librefolio python dev.py backup restore /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip

# 2. Restart LibreFolio: its next start applies the restore
docker compose restart librefolio

# 3. See how it went
docker compose exec librefolio python dev.py backup pending
```

- 🧪 L'étape 1 exécute la même vérification que `--dry-run`, affiche le même rapport, puis vous demande de saisir `restore`. Rien ne change encore : LibreFolio continue de fonctionner sur ses données, la restauration attend le prochain démarrage.
- 🖥️ Installation sur l'hôte : `pipenv run ./dev.py backup restore <archive>`, puis arrêtez tout le serveur et [redémarrez-le](cli_tools.md#start-the-server) : jamais un seul worker.
- ⏳ Une fois LibreFolio redémarré, `backup pending` indique `✅ The last restore was applied on …`. Avant le redémarrage, `backup pending --cancel` abandonne la restauration en attente, avec sa copie vérifiée.
- 🤖 Dans un script, `--yes` confirme sans demander.
- 🔐 Sauvegarde sécurisée (`.lfbk`) : `backup restore` demande le mot de passe avant la vérification, ou le lit avec `--password-file` ou `--password-stdin`, comme le fait `inspect` ([Vérifier une sauvegarde](#check)) : dans un script, l'une des deux options avec `--yes`.
- 📖 Plus d'informations : [Restaurer une archive](cli_backup.md#backup-restore) et [Suivre ou annuler une restauration](cli_backup.md#backup-pending) dans Outils d’administration en ligne de commande : sauvegardes.

### 🔄 Ce que fait le prochain démarrage {: #next-start }

- 🔀 **L'échange.** La base de données et les trois dossiers de fichiers sont échangés avec la copie vérifiée, en un instant quelle que soit leur taille. `secrets/`, `logs/`, `scheduler_state.json` et `backups/` restent tels quels : l'installation conserve sa propre clé d'instance. La clé que transporte une sauvegarde sécurisée n'est jamais mise à sa place : la vérification a déjà rechiffré les clés des fournisseurs de données sur la copie, avec la clé de cette installation.
- 🚪 **Toutes les sessions prennent fin.** Chacun se reconnecte, sur chaque appareil, avec un compte de la sauvegarde et le mot de passe qu'il avait alors.
- 🔗 **Les liens à usage unique sont révoqués.** Aucun lien d'invitation, de réinitialisation de mot de passe ou de vérification d'e-mail envoyé auparavant ne fonctionne plus, pas même ceux de la sauvegarde : renvoyez-en. Un compte encore en attente de sa vérification d'e-mail cesse d'attendre : lorsque son propriétaire demande un nouveau lien à la page de connexion, la page répond que le compte est désactivé. Un administrateur le réactive avec **Réactiver** ([Ce que fait chaque action](users/accounts.md#actions)) ou le supprime ([Supprimer un compte](users/delete.md#delete)) afin que son propriétaire s'inscrive à nouveau.
- ✅ **Le premier démarrage doit aboutir.** C'est seulement alors que la restauration est conservée et que les anciennes données sont supprimées. S'il échoue (migration échouée, fichier endommagé), le démarrage suivant rétablit tout seul les anciennes données, et `backup pending`, comme la carte dans Paramètres › Administration › Sauvegarde, indique que le retour en arrière a été effectué, avec la raison.

### 🔌 Qui redémarre LibreFolio {: #supervisors }

Vous lancez la restauration : avec le redémarrage de la ligne de commande, ou avec **Restaurer et redémarrer** dans Paramètres › Administration › Sauvegarde, qui arrête LibreFolio. Rien dans LibreFolio ne redémarre le serveur : ce qui le supervise le fait, après cet arrêt et après un premier démarrage qui échoue, afin que le démarrage suivant rétablisse les données.

| Superviseur | Redémarre LibreFolio tout seul |
| --- | --- |
| Docker Compose | Avec `restart: unless-stopped`, dans les deux fichiers compose fournis par LibreFolio |
| systemd | Avec `Restart=always` |
| Aucun | Non : démarrez LibreFolio vous-même, et la restauration, ou le retour en arrière, se produit à ce démarrage |

**Restaurer et redémarrer** arrête LibreFolio proprement : une politique qui ne redémarre qu'après un échec, comme `on-failure`, ne le démarre pas après cet arrêt.

---

## 🔗 Voir aussi

- 📄 **[Sauvegardes : sauvegardes scellées](backup_sealed.md)** — Sauvegardes scellées : une clé au lieu d'un mot de passe
- 📄 **[Sauvegardes : déplacement et dépannage](backup_moving.md)** — Ramenez votre LibreFolio chez vous, quand quelque chose ne va pas
- 🛠️ **[Outils d’administration en ligne de commande : sauvegardes](cli_backup.md)** — « Sauvegarder l'instance » : toutes les options et tous les messages de `backup create`, `inspect`, `restore`, `decrypt` et `pending`, et « Sauvegarder avec Docker »
- 📂 **[Structure du système de fichiers](filesystem.md)** — Le répertoire de données, `secrets/` et une copie faite à la main
- 🐳 **[Installation avec Docker](../user/installation.md)** — Installer LibreFolio et le mettre à jour
- 👥 **[Utilisateurs et invitations](users/index.md)** — Réactiver ou supprimer des comptes et envoyer de nouveaux liens
- 📧 **[E-mail](email.md)** — Les variables d'e-mail, qu'aucune archive ne contient
- 📝 **[Variables d'environnement](configuration/index.md)** — « La clé d'instance » et toutes les options de `.env`
- 🧑‍💻 Pour les développeurs : **[Restaurer une sauvegarde](../developer/architecture/security/backup-restore.md#backup-restore)** — L'échange, le journal, le retour en arrière et le redémarrage
- 🧑‍💻 Pour les développeurs : **[Sauvegardes sécurisées (`.lfbk`)](../developer/architecture/security/secure-backups.md#secure-backups)** — L'enveloppe, le mot de passe et la clé d'instance qu'une sauvegarde sécurisée transporte
- 🧑‍💻 Pour les développeurs : **[Sauvegardes scellées (`.tar`)](../developer/architecture/security/sealed-backups.md#sealed-backups)** — Les trois membres, age via `pyrage` et le lecteur strict
