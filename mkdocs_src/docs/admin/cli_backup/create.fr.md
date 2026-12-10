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

| Option | Effet |
| --- | --- |
| aucune | **L’archive reste sur le serveur**, dans un dossier qui lui est propre dans `backups/` : `backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip` (horodatage, origine `cli`, code court). Rien n’est copié ni déplacé. Elle apparaît dans **Paramètres › Administration › Sauvegarde** et dans le nettoyage automatique : [Sauvegardes conservées sur le serveur](../backup_restore/kept.md#kept-backups) |
| `-o`, `--output PATH` | **L’archive y est copiée**, rien ne reste dans `backups/`. Un dossier existant : l’archive avec son nom par défaut à l’intérieur. Tout autre chemin, même avec un `/` final : le fichier de l’archive, qui ne doit pas exister et n’est jamais renommé ; les dossiers manquants ne sont créés qu’au déplacement, ainsi une sauvegarde échouée ne laisse aucun dossier vide derrière elle. Vérifié avant le début de la sauvegarde : la commande doit pouvoir y écrire |
| `--encrypt` | [Archive sécurisée](secure.md#backup-secure) `.lfbk`, mot de passe demandé deux fois |
| `--password-file FILE`, `--password-stdin` | Archive sécurisée avec le mot de passe lu dans un fichier ou sur l’entrée standard, sans `--encrypt` |
| `--recipient age1…`, `--sealed` | [Archive scellée](sealed.md#backup-sealed) `.tar`, sans mot de passe |

Bon à savoir :

- ✅ Elle se termine par `✅ Backup written: <path>`, la taille et la durée, `SHA-256: <checksum>`, les éventuels avertissements et le rappel `🔒 The archive holds every user's data: keep it private.` (archive sécurisée : `🔐 Encrypted with your password: only that password opens it, and LibreFolio cannot recover a lost one.`). Elle sort avec `0` lorsque l’archive est à l’endroit demandé, avertissements compris ; `1` sinon.
- 🟢 Le serveur continue de fonctionner et d’écrire : la base de données est copiée avec `VACUUM INTO` de SQLite, un instantané cohérent, puis la copie passe le contrôle d’intégrité et le contrôle des clés étrangères.
- 🏷️ Le nom vient de l’horodatage de début de la sauvegarde, en UTC : `librefolio-backup-20261015-121500.zip`, `.lfbk` pour une archive sécurisée. Dans un dossier `--output` qui contient déjà ce nom, après deux sauvegardes dans la même seconde par exemple : `librefolio-backup-20261015-121500-2.zip`, puis `-3`, et ainsi de suite. Une archive ne remplace jamais un fichier.
- 🧾 Après le chemin, la commande affiche `SHA-256: <64 hexadecimal digits>`, la somme de contrôle de l’archive : comparez-la avec celle du fichier une fois qu’il est sur un autre disque.
- 💽 **Espace** : vérifié avant l’écriture, dans le `backups/` du répertoire de données, même avec `-o` : environ deux fois la base de données, plus les fichiers, plus une petite marge. Insuffisant, ou un disque ou un quota qui se remplit pendant la sauvegarde → `❌ Backup failed (backup_no_space): not enough free space`. Avec `-o` sur un autre disque, l’espace disponible y est vérifié une fois l’archive construite et sa taille connue.
- 🛟 Si l’archive terminée ne peut pas aller vers `-o` (un fichier portant ce nom est apparu entre-temps, des dossiers qui ne peuvent pas être créés, l’autre disque plein, une erreur d’écriture) → elle reste dans `backups/` comme fichier isolé : hors de la liste des sauvegardes conservées, jamais supprimé par le nettoyage automatique. La commande sort avec `1`. Un déplacement qui échoue à mi-chemin ne laisse aucun fichier partiel derrière lui.
- 🚦 Une sauvegarde à la fois : si une autre est en cours, la commande s’arrête et vous demande de réessayer lorsque l’autre est terminée.
- 🔒 Sans mot de passe, l’archive n’est pas chiffrée : elle est écrite en `0600`, lisible et modifiable par son propriétaire uniquement. Conservez-la, ainsi que chaque copie, aussi privée que le répertoire de données.
- 🗑️ Les sauvegardes dans `backups/` restent jusqu’à ce que vous les supprimiez depuis **Paramètres › Administration › Sauvegarde** ou depuis le dossier, ou jusqu’à ce que le [nettoyage automatique](../backup_restore/kept.md#backup-cleanup) les supprime, à l’exception de la plus récente. Fichiers isolés d’une version antérieure : [Sauvegardes conservées sur le serveur](../backup_restore/kept.md#kept-backups). `backups/` se trouve sur le disque des données : copiez les archives sur un autre disque, un NAS ou hors site, ou écrivez-les directement là avec `-o`.
- 🔗 Gardez `backups/` comme un vrai dossier, jamais un lien vers un NAS ou un autre disque : chaque archive y est construite, même avec `-o`. Un lien, ou un fichier, à sa place → `❌ <data dir>/backups is not a plain folder (a link, or a file): …`.

??? note "⚠️ Avertissements et erreurs — ce que signifient les messages"

    **Avertissements** : l’archive est écrite malgré tout.

    - `The database failed its integrity check` ou `The database has foreign-key violations` : la base de données est dans l’archive telle quelle ; `backup inspect` montre le résultat du contrôle.
    - `Left out (<n>): links, special files, files or folders that could not be read, or files removed during the backup`, puis les entrées, au maximum 50 : elles ne sont pas dans l’archive. Les liens ne sont jamais suivis, même lorsqu’un dossier entier comme `custom-uploads/` est un lien vers un autre disque.
    - `The instance key cannot be used: the secure backup was made without it, so saved provider keys must be entered again after a restore` : une [archive sécurisée](secure.md#backup-secure) sans la clé.

    **Pas à l’endroit demandé** : l’archive est écrite, code de sortie `1`.

    - `⚠️ <reason>: the archive was written to <path> instead`, puis les lignes habituelles : `-o` n’a pas pu recevoir l’archive, qui se trouve dans `backups/` comme fichier isolé, hors de la liste des sauvegardes conservées. Déplacez-la où vous voulez.
    - `❌ <reason>: the archive stays in <path>. Move it within the hour: the next backup after that removes it.` : `backups/` n’a pas pu la recevoir non plus. Elle se trouve dans le dossier de travail, dans `backups/.jobs/`, que la première sauvegarde ou le premier démarrage de LibreFolio après cette heure supprime : déplacez-la avant.

    **Erreurs** : aucune archive écrite, code de sortie `1`.

    - `❌ No data directory at <path>` ou `❌ No database at <path>: nothing to back up` : la commande utilise le [répertoire de données](../filesystem.md) avec lequel LibreFolio est configuré ; vérifiez `LIBREFOLIO_DATA_DIR`.
    - `❌ <path> already exists: choose another name or folder`, `❌ <path> is not a folder: choose another path` (un fichier se trouve là où le chemin a besoin d’un dossier) ou `❌ cannot write into <folder>: choose another folder, or run the command as a user who can` : `-o` ne peut pas recevoir l’archive. La sauvegarde n’a pas commencé.
    - `❌ <data dir>/backups is not a plain folder (a link, or a file): …` : refaites de `backups/` un vrai dossier. `❌ The backup could not run in <data dir>/backups: <reason>` : le dossier de travail ne peut pas y être préparé, par exemple parce que le répertoire de données n’est pas accessible en écriture.
    - `❌ Backup failed (backup_no_space): not enough free space` : espace insuffisant au départ, ou un disque ou un quota qui s’est rempli pendant la sauvegarde, même au milieu d’un fichier. Libérez de l’espace sur le disque du répertoire de données.
    - `❌ Backup failed (backup_failed): the cause is in the log above` : toute autre erreur, par exemple un fichier qui échoue pendant sa copie dans l’archive (une erreur de lecture à mi-chemin) : une partie de fichier ne peut pas être retirée d’un zip, donc toute la sauvegarde s’arrête. Un fichier qui échoue avant la copie est plutôt laissé de côté avec l’avertissement ci-dessus.

## 🗃️ Où restent les sauvegardes {: #backup-kept }

La commande, l’application et le panneau d’hébergement laissent les sauvegardes terminées dans `backups/`, un dossier chacune : `librefolio-backup-<date>-<time>-<origin>-<id>`, origine `cli` pour la commande, `ui` pour l’application et `panel` pour le panneau d’hébergement. `backups/.jobs/` ne contient qu’une sauvegarde en cours ou une sauvegarde qui a échoué.

| Que faire avec elles | Où |
| --- | --- |
| Les lister, les télécharger, les supprimer | **Paramètres › Administration › Sauvegarde**, ou **Fichiers › Sauvegardes** (administrateurs uniquement) : [Sauvegardes conservées sur le serveur](../backup_restore/kept.md#kept-backups) |
| Supprimer les plus anciennes d’elles-mêmes, jamais la plus récente : taille totale et âge maximal, tous deux facultatifs | [Nettoyage automatique](../backup_restore/kept.md#backup-cleanup). La commande les applique après chaque sauvegarde, comme le fait l’application |
| Vérifier ou restaurer une archive conservée depuis la ligne de commande | `backup inspect` ou `backup restore`, avec le chemin affiché par `backup create` |

💽 Une copie sur le disque de vos données n’est pas une vraie sauvegarde : copiez l’archive sur un autre disque, ou utilisez `--output`.
