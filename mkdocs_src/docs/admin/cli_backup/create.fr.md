# 📦 Créer une archive {: #create-an-archive }

**Où : terminal du serveur, dossier LibreFolio** (Docker : [dans le conteneur](docker.md#backup-docker)).

```bash
# Keep an archive in its own folder of <data dir>/backups/, and print its SHA-256
pipenv run ./dev.py backup create

# Copy it into another folder instead, which must already exist
pipenv run ./dev.py backup create -o /mnt/nas/librefolio/

# Or give the archive a name of your own
pipenv run ./dev.py backup create -o /mnt/nas/librefolio/before-update.zip

# A secure archive (.lfbk): the password is asked twice
pipenv run ./dev.py backup create --encrypt -o /mnt/nas/librefolio/
```

Résultat : l’archive zip, à l’endroit choisi avec les options ci-dessous, et sa somme de contrôle affichée.

---

## ⚙️ Options {: #create-options }

### `-o`, `--output PATH` {: #create-output }

**L’archive y est copiée**, et rien ne reste dans `backups/`. Un dossier existant reçoit l’archive avec son nom par défaut ; tout autre chemin, même avec un `/` final, est le fichier de l’archive, qui ne doit pas exister et n’est jamais renommé.

**Par défaut** : **l’archive reste sur le serveur**, dans un dossier qui lui est propre dans `backups/` : `backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip` (horodatage, origine `cli`, code court), déplacée là depuis le [dossier de travail](../filesystem.md#work-folder) une fois construite. Elle apparaît dans **Paramètres › Administration › Sauvegarde** et dans le nettoyage automatique : [Sauvegardes conservées sur le serveur](../backup_restore/kept.md#kept-backups).

Le chemin est vérifié avant le début de la sauvegarde : la commande doit pouvoir y écrire.

```mermaid
flowchart LR
    B["Construite dans<br/>le dossier de travail"] --> O{"-o indiqué ?"}
    O -- non --> K["Conservée dans son dossier<br/>de backups/"]
    O -- oui --> M{"-o la reçoit ?"}
    M -- oui --> X["Déplacée là"]
    M -- non --> L["Fichier isolé<br/>dans backups/, exit 1"]
    L -. backups/ refuses too .-> J["Reste dans le dossier de travail :<br/>déplacez-la maintenant"]
```

Chaque archive est d’abord construite dans le [dossier de travail](../filesystem.md#work-folder), en dehors du répertoire de données, quoi que dise `-o` ; son état est écrit dans `backups/.jobs/`, donc `backups/` doit être un vrai dossier même avec `-o`.

### `--encrypt` {: #create-encrypt }

Une [archive sécurisée](secure.md#backup-secure) `.lfbk`, avec le mot de passe demandé deux fois au terminal.

**Par défaut** : désactivé, une archive zip.

### `--password-file FILE`, `--password-stdin` {: #create-password }

Une archive sécurisée avec le mot de passe lu dans un fichier ou sur l’entrée standard, sans `--encrypt`.

**Par défaut** : désactivé. D’où peut venir le mot de passe : [Une archive sécurisée](secure.md#secure-password).

### `--recipient age1…`, `--sealed` {: #create-sealed }

Une [archive scellée](sealed.md#backup-sealed) `.tar`, sans mot de passe à donner.

**Par défaut** : désactivé.

---

## 💡 Bon à savoir {: #create-good-to-know }

- ✅ Elle se termine par `✅ Backup written: <path>`, la taille, la durée et `SHA-256: <checksum>` : comparez cette somme de contrôle avec celle du fichier une fois qu’il est sur un autre disque. Code de sortie `0` lorsque l’archive est à l’endroit demandé, avertissements compris ; `1` sinon, et pour une [base de données endommagée](#create-damaged) sans `-o`.
- 🟢 Le serveur continue de fonctionner et d’écrire : la base de données est copiée avec `VACUUM INTO` de SQLite, un instantané cohérent, puis la copie passe le contrôle d’intégrité et le contrôle des clés étrangères. Une copie qui échoue au contrôle d’intégrité est refaite, jusqu’à trois copies.
- 🏷️ Le nom est l’horodatage de début de la sauvegarde, en UTC : `librefolio-backup-20261015-121500.zip` (`.lfbk` pour une archive sécurisée). Un nom déjà présent dans un dossier `--output` devient `…-2.zip`, puis `-3` : une archive ne remplace jamais un fichier.
- 🚦 Une sauvegarde à la fois : si une autre est en cours, la commande s’arrête et vous demande de réessayer plus tard.
- 🔒 Sans mot de passe, l’archive n’est pas chiffrée : elle est écrite en `0600`, pour son propriétaire uniquement. Conservez-la, ainsi que chaque copie, aussi privée que le répertoire de données. La commande vous le rappelle : `🔒 The archive holds every user's data: keep it private.`

??? info "💽 Espace, et un `-o` qui échoue"

    - **Espace** : vérifié avant l’écriture, dans le dossier de travail, et à nouveau avant qu’une archive conservée soit déplacée dans `backups/` : [L’espace nécessaire à une sauvegarde](../backup_restore/space.md#backup-space). Pour une sauvegarde conservée, le [nettoyage automatique](../backup_restore/kept.md#backup-cleanup) peut d’abord libérer de la place. Insuffisant, ou un disque ou un quota qui se remplit pendant la sauvegarde → `❌ Backup failed (backup_no_space): not enough free space`.
    - Avec `-o` sur un autre disque que le dossier de travail, l’espace disponible y est vérifié une fois l’archive construite et sa taille connue. Les dossiers manquants de `-o` ne sont créés qu’au déplacement, ainsi une sauvegarde échouée ne laisse aucun dossier vide derrière elle.
    - **Un `-o` qui ne peut pas recevoir l’archive terminée** : un fichier portant ce nom est apparu entre-temps, des dossiers qui ne peuvent pas être créés, l’autre disque plein, une erreur d’écriture. L’archive reste dans `backups/` comme fichier isolé, hors de la liste des sauvegardes conservées et jamais supprimée par le nettoyage automatique. Code de sortie `1`.
    - Un déplacement qui échoue à mi-chemin ne laisse aucun fichier partiel derrière lui.
    - **`backups/` doit être un vrai dossier**, jamais un lien vers un NAS ou un autre disque : chaque sauvegarde y enregistre son état, même avec `-o`. Un lien, ou un fichier, à sa place → `❌ <data dir>/backups is not a plain folder (a link, or a file): …`.
    - Une archive sécurisée se termine par `🔐 Encrypted with your password: only that password opens it, and LibreFolio cannot recover a lost one.`

### 🩺 Une base de données endommagée {: #create-damaged }

Quand trois copies sur trois échouent au contrôle d’intégrité, quelque chose dans la base de données est endommagé :

- **Sans `-o`**, la sauvegarde n’est pas conservée dans `backups/`, elle ne prend donc jamais la place d’une sauvegarde saine. La commande affiche `❌ Backup not kept: the database failed its integrity check, three copies out of three`, puis le chemin de l’archive dans le [dossier de travail](../filesystem.md#work-folder), et se termine avec le code de sortie `1`. Déplacez l’archive maintenant si vous la voulez : le prochain démarrage du serveur la supprime, et la prochaine sauvegarde après une heure aussi.
- **Avec `-o`**, l’archive va à l’endroit demandé, avec un avertissement et le code de sortie `0`.

Comment revenir à une base de données saine : [Une base de données endommagée](../backup_restore/damaged_database.md#damaged-database).

??? note "⚠️ Avertissements et erreurs — ce que signifient les messages"

    **Avertissements** : l’archive est écrite malgré tout.

    - `The database failed its integrity check` (avec `-o` ; sans lui, voir [Une base de données endommagée](#create-damaged)) ou `The database has foreign-key violations` : la base de données est dans l’archive telle quelle ; `backup inspect` montre le résultat du contrôle.
    - `Left out (<n>): links, special files, files or folders that could not be read, or files removed during the backup`, puis les entrées, au maximum 50 : elles ne sont pas dans l’archive. Les liens ne sont jamais suivis, même lorsqu’un dossier entier comme `custom-uploads/` est un lien vers un autre disque.
    - `The instance key cannot be used: the secure backup was made without it, so saved provider keys must be entered again after a restore` : une [archive sécurisée](secure.md#backup-secure) sans la clé.

    **Pas à l’endroit demandé** : l’archive est écrite, code de sortie `1`.

    - `⚠️ <reason>: the archive was written to <path> instead`, puis les lignes habituelles : `-o` n’a pas pu recevoir l’archive, qui se trouve dans `backups/` comme fichier isolé, hors de la liste des sauvegardes conservées. Déplacez-la où vous voulez.
    - `❌ The archive could not be moved to --output` : `backups/` n’a pas pu la recevoir non plus. Elle se trouve dans le [dossier de travail](../filesystem.md#work-folder) : déplacez-la maintenant, car le prochain démarrage du serveur la supprime, et la prochaine sauvegarde après une heure aussi.

    **Erreurs** : aucune archive écrite, code de sortie `1`.

    - `❌ No data directory at <path>` ou `❌ No database at <path>: nothing to back up` : la commande utilise le [répertoire de données](../filesystem.md) avec lequel LibreFolio est configuré ; vérifiez `LIBREFOLIO_DATA_DIR`.
    - `❌ <path> already exists: choose another name or folder`, `❌ <path> is not a folder: choose another path` (un fichier se trouve là où le chemin a besoin d’un dossier) ou `❌ cannot write into <folder>: choose another folder, or run the command as a user who can` : `-o` ne peut pas recevoir l’archive. La sauvegarde n’a pas commencé.
    - `❌ <data dir>/backups is not a plain folder (a link, or a file): …` : refaites de `backups/` un vrai dossier. `❌ The backup could not run in <data dir>/backups: <reason>` : le dossier de la sauvegarde ne peut pas y être créé, par exemple parce que le répertoire de données n’est pas accessible en écriture.
    - Une ligne `❌` qui nomme un dossier du dossier de travail : il enfreint l’une des règles de [`LIBREFOLIO_WORK_DIR`](../configuration/server.md#librefolio-work-dir) (un lien, un fichier, celui d’un autre utilisateur, lisible par d’autres).
    - `❌ Backup failed (backup_no_space): not enough free space` : espace insuffisant au départ, ou un disque ou un quota qui s’est rempli pendant la sauvegarde, même au milieu d’un fichier. Libérez de l’espace sur le disque du dossier de travail ou, pour une sauvegarde conservée, sur le disque du répertoire de données.
    - `❌ Backup failed: the database is damaged (backup_database_damaged)` : une partie du fichier de la base de données est illisible, aucune copie ne peut donc en être faite. Suivez [Une base de données endommagée](../backup_restore/damaged_database.md#damaged-database).
    - `❌ Backup failed (backup_failed): the cause is in the log above` : toute autre erreur, par exemple une erreur de lecture à mi-chemin d’un fichier en cours de copie dans l’archive.
    - Une partie de fichier ne peut pas être retirée d’un zip, donc toute la sauvegarde s’arrête ; un fichier qui échoue avant la copie est plutôt laissé de côté avec l’avertissement ci-dessus.

## 🗃️ Où restent les sauvegardes {: #backup-kept }

La commande et l’application laissent les sauvegardes terminées dans `backups/`, un dossier chacune : `librefolio-backup-<date>-<time>-<origin>-<id>`, origine `cli` pour la commande et `ui` pour l’application.

`backups/.jobs/` contient l’état d’une sauvegarde en cours, d’une sauvegarde échouée et de celle d’un panneau d’hébergement jusqu’à ce que le panneau la supprime, une heure environ après sa fin au plus tard. Leurs fichiers sont dans le [dossier de travail](../filesystem.md#work-folder).

| Que faire avec elles | Où |
| --- | --- |
| Les lister, les télécharger, les supprimer | **Paramètres › Administration › Sauvegarde**, ou **Fichiers › Sauvegardes** (administrateurs uniquement) : [Sauvegardes conservées sur le serveur](../backup_restore/kept.md#kept-backups) |
| Supprimer les plus anciennes d’elles-mêmes, jamais la plus récente ni la plus récente saine : taille totale et âge maximal, tous deux facultatifs | [Nettoyage automatique](../backup_restore/kept.md#backup-cleanup). La commande les applique après chaque sauvegarde, comme le fait l’application |
| Vérifier ou restaurer une archive conservée depuis la ligne de commande | `backup inspect` ou `backup restore`, avec le chemin affiché par `backup create` |

💽 Une copie sur le disque de vos données n’est pas une vraie sauvegarde : copiez l’archive sur un autre disque, ou utilisez `--output`.

??? info "Données d’une version antérieure"

    Un dossier dont l’origine est `panel` contient la sauvegarde d’un panneau d’hébergement conservée par une version antérieure : la liste l’affiche comme **Panneau d’hébergement** ([Sur le disque](../backup_restore/kept.md#on-disk)).
