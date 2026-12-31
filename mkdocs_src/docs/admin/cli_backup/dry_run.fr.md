# 🧪 Essayer une restauration sur une copie {: #backup-restore-dry-run }

**Où : terminal du serveur, dossier LibreFolio** (Docker : [dans le conteneur](docker.md#backup-docker)). Elle fonctionne sur n’importe quelle installation disposant d’un répertoire de données, y compris une nouvelle : elle n’utilise jamais la base de données de l’instance, et le serveur peut continuer de fonctionner.

```bash
# Check an archive for a restore, on a copy: the instance stays as it is
pipenv run ./dev.py backup restore /mnt/nas/librefolio/librefolio-backup-20261015-121500.zip --dry-run
```

Résultat : l’archive est décompressée dans une copie, `jobs/stage-<id>/` dans le [dossier de travail](../filesystem.md#work-folder), mise à niveau et vérifiée. Puis le rapport indique ce que ferait une restauration et la copie est supprimée.

```mermaid
flowchart LR
    A["Archive"] --> D{"Sécurisée ?"}
    D -- oui --> P["Déchiffrer<br/>avec le mot de passe"]
    D -- non --> C
    P --> C["Contrôler les entrées<br/>et l’espace"]
    C --> U["Décompresser<br/>dans la copie"]
    U --> R{"Révision"}
    R -- identique --> V
    R -- plus ancienne --> M["Mettre à niveau<br/>la copie"]
    M --> V["Vérifier base de données,<br/>administrateurs,<br/>secrets, espace"]
    V --> O["Rapport"]
    O --> X["Copie supprimée"]
    R -- inconnue --> F["Refusée<br/>avec un code"]
    C -. refused .-> F
    U -. refused .-> F
    V -. blocked .-> F
```

Les flèches en pointillés du schéma expliquent pourquoi un essai est sans risque : quoi qu’il arrête le contrôle, il l’arrête sur la copie, et l’instance n’est jamais touchée.

- ✅ Elle se termine par `✅ The archive can be restored. Dry run: the instance was left as it is, and the copy removed.`, code de sortie `0`.
- ❌ Code de sortie `1` lorsque l’archive est refusée ou la restauration bloquée : une ligne avec un code entre parenthèses, comme `❌ The file is not a LibreFolio backup (not_a_backup)`. Rien de la copie ne reste ([les codes](#dry-run-refusals)).
- ♻️ Sans `--dry-run`, le même contrôle constitue la première moitié d’une restauration : [Restaurer une archive](restore.md#backup-restore).
- 🔐 Une [archive sécurisée](secure.md#backup-secure) demande d’abord le mot de passe, comme le fait `inspect`, et est déchiffrée dans le dossier de travail sous `jobs/check-<id>/archive.zip`, supprimée une fois décompressée.
- 🧹 Un contrôle interrompu brutalement laisse cette archive, ou sa partie `archive.zip.part` : le démarrage suivant de LibreFolio la supprime.

---

## 🔎 Ce qu’elle vérifie {: #dry-run-checks }

Sept étapes, qui s’arrêtent à la première qui refuse l’archive. Le terminal affiche la phase : `… decrypting` pour une archive sécurisée, `… checking`, `… unpacking`, `… upgrading`, `… verifying`.

1. **Une archive LibreFolio**, avec son `manifest.json` : un répertoire de données zippé à la main n’en est pas une. Avant qu’un octet ne soit écrit, chaque entrée est listée par le manifeste (ou annoncée, pour la clé d’instance) et a la taille indiquée par le manifeste.
    - Chaque entrée est un fichier simple : pas un dossier, un lien ou une entrée chiffrée.
    - Chaque nom est unique, même en ignorant la casse.
    - L’ensemble tient dans l’espace libre.
2. **Décompressée** : chaque entrée va dans un nouveau fichier de la copie, jamais via un lien ni par-dessus un autre fichier, et son SHA-256 est comparé au manifeste. Le schéma de la base de données est lu sans en exécuter aucune partie : un déclencheur, une vue ou une table virtuelle, que LibreFolio ne crée jamais, refuse l’archive (`database_foreign_objects`).
3. **La révision décide** : la révision de migration (Alembic), issue du manifeste et confirmée par la base de données.
    - la même que celle de ce LibreFolio : restaurée telle quelle ;
    - plus ancienne : la copie est mise à niveau vers la révision de ce LibreFolio, dans un processus séparé, arrêté après une heure ;
    - inconnue, très probablement plus récente : `revision_unknown`. Mettez d’abord LibreFolio à jour : une base de données n’est jamais rétrogradée.

    Puis les [corrections post-migration](../cli_tools/post_migration_fixes.md#post-migration-fixes) s’exécutent sur la copie, comme à chaque démarrage.

4. **Vérifiée avant et après** : avant la mise à niveau, la copie passe le contrôle d’intégrité de SQLite, contient exactement les lignes comptées par le manifeste et aucun texte qui ne soit pas en UTF-8 (LibreFolio n’en écrit pas, et le serveur ne pourrait pas le lire). Après la mise à niveau, elle repasse le contrôle d’intégrité.
    - Les lignes modifiées par une migration et les références brisées (clés étrangères), conservées telles quelles, sont des avertissements, pas des refus.
5. **Administrateurs** : sans administrateur actif dans la sauvegarde, la restauration est bloquée : personne ne pourrait gérer l’instance ensuite.
6. **Secrets enregistrés** : l’instance conserve sa propre [clé d’instance](../configuration_secrets/instance_key.md#instance-key). Les secrets de plugin enregistrés, comme la clé API d’une source de données, sont rechiffrés sur la copie avec elle lorsque leur clé est connue :
    - l’archive contient la clé qui les a chiffrés, ou
    - vous la fournissez avec `--instance-key-file` ([La clé d’instance d’une autre installation](instance_key.md#backup-restore-instance-key)).

    Les autres sont comptés, pour être saisis de nouveau après la restauration. Une copie sans secrets ne lit même pas la clé de cette instance.

7. **Limite d’espace** : lorsque l’instance a une limite d’espace et que les données après la restauration (la base et les fichiers de la copie, plus ce qui reste) la dépasseraient, la restauration est bloquée. Relevez la limite pour la commande avec `LIBREFOLIO_STORAGE_LIMIT_MB` (`0` pour aucune limite), ou dans **Fichiers › Avancé**. Avec une limite ou sans, la restauration est aussi bloquée lorsque son démarrage laisserait moins de 64 Mo libres sur le disque des données : ce démarrage écrit la sauvegarde de sécurité des données actuelles et, avec le dossier de travail sur un autre disque, les données restaurées copiées ([La réserve du disque](../backup_restore/space.md#disk-reserve)).

---

## 📋 Le rapport : ce que signifie chaque ligne {: #dry-run-report }

- 📦 Qui a créé l’archive et quand (`Made by LibreFolio <version> (<how>) on <date> UTC`), et ce qu’une restauration fait de la base de données : `this LibreFolio's own: restored as it is`, ou `upgraded on the copy to <revision> (<n> migrations)`, puis chaque migration avec la première ligne de sa description.
- 🩹 Les corrections post-migration qui ont modifié quelque chose sur la copie, s’il y en a.
- 🔢 Lignes, tables et taille de la base de données, puis les tables dont les lignes ont changé avec la mise à niveau, sous la forme `<table> (<before> → <after>)`, avec `—` pour une table qui n’existait pas.
- 📁 Nombre et taille des fichiers, et `Secure backup: decrypted with its password` pour une archive sécurisée.
- 🗝️ La clé d’instance : `Instance key: included` ou `Instance key: not included`, ou `Instance key: not included; given with --instance-key-file` avec cette option.
- 🔑 Les clés de fournisseur enregistrées : `Saved provider keys: <n> re-encrypted with this instance's key`. Celles que la clé de l’archive, ou la clé fournie, n’a pas lues, ou toutes lorsqu’il n’y a pas de clé : `⚠️ <n> saved provider keys cannot be read with this instance's key: enter them again after the restore`.
- 👑 Les administrateurs, et ce qu’une restauration signifiera pour tout le monde : `After a restore you sign in with one of them, with the password of then; every session open now ends.` et `Invitations and links sent before the restore will have expired: send them again if needed.`

### ⚖️ Les totaux de contrôle du grand livre {: #dry-run-ledger }

Les liquidités de chaque courtier dans chaque devise et la quantité de chaque position, à partir des seules transactions, sans prix, taux de change, coût ni date. Ils sont enregistrés dans le manifeste à la création, et relus sur la copie une fois qu’elle est à jour. Une différence est un avertissement, jamais un refus : une migration peut corriger des données.

| Ligne | Signification |
| --- | --- |
| `Ledger totals: the same as when the backup was made` | Rien n’a changé |
| `⚠️ Ledger totals differ from the backup's (<n> lines):` | Suivent les lignes qui diffèrent, liquidités d’abord, au maximum 20 ; `… and <n> more` compte celles omises |
| `Ledger totals: not recorded in this archive` | Une archive créée sans eux, ou dont les totaux n’ont pas pu être lus à la création |
| `Ledger totals: recorded by another version of the method, not compared` | Les deux méthodes ne peuvent pas être comparées |
| `⚠️ Ledger totals: could not be read on the copy` | Les totaux de la copie n’ont pas pu être calculés |

Chaque ligne qui diffère se lit `broker <id>, <currency> cash: <before> → <after>` ou `broker <id>, asset <id> quantity: <before> → <after>` : le montant de la sauvegarde avant la flèche, celui de la copie après, `—` pour zéro. Les numéros sont ceux des adresses `/brokers/<id>` et `/assets/<id>` dans l’application : comparez les lignes avec l’instance dont vient la sauvegarde.

!!! example "Une ligne qui diffère"

    `broker 3, EUR cash: 1000.00 → 950.00` : sur la sauvegarde, le courtier 3 détenait 1 000,00 EUR de liquidités ; sur la copie à jour, il en détient 950,00 EUR. Une transaction de 50,00 EUR manque ou a été modifiée entre les deux.

### ⚠️ Avertissements et blocages {: #dry-run-warnings }

Les avertissements laissent la restauration se poursuivre :

- `The upgrade changed the rows of some tables (listed above)`
- `The backup's database has broken references: they are kept as they are`
- `The upgrade added broken references to the copy`
- `The ledger's totals differ from those the backup recorded (listed above)`
- `The ledger's totals could not be read on the copy`
- `Some currency codes in the backup are not ISO 4217 codes, names or numbers an earlier version saved: an edit of their rows is refused until they are corrected (./dev.py db currencies lists them after the restore)`, comme l’explique [Codes de devise qui ne sont pas des codes ISO](../cli_tools/currency_codes.md#currency-codes).

👥 Une sauvegarde avec plus de comptes actifs que ne l’autorise `LIBREFOLIO_MAX_USERS` ajoute une ligne, une seule fois, sans noms ni adresses : `⚠️ The backup holds <n> active accounts; this instance accepts <m> (LIBREFOLIO_MAX_USERS): at the first sign-in the administrator chooses who keeps access, the others are deactivated (not deleted)`.

Cette ligne ne fait qu’informer : `backup restore --yes` confirme et `--dry-run` sort avec `0`, comme pour toute sauvegarde.

Les blocages arrêtent la restauration :

- `❌ The backup has no active administrator: after a restore nobody could manage the instance` ;
- `❌ The data after the restore would take <size>, past the space limit of <n> MB: set LIBREFOLIO_STORAGE_LIMIT_MB to at least <m> for this command (0 for no limit), or raise the limit in Files › Advanced, and check again`, avec `; the disk also needs at least <size> more free` lorsque le disque manque aussi d’espace ;
- `❌ The restore would leave the disk with less free than the 64.0 MB LibreFolio always keeps: free at least <size> on it, and check again`, lorsque seul le disque manque d’espace.

---

## 💡 Bon à savoir {: #dry-run-good-to-know }

- 💽 La copie a besoin d’espace libre sur le disque du dossier de travail : le contenu décompressé de l’archive, plus deux fois sa base de données pour la mise à niveau, plus 64 Mo (`backup inspect` affiche ces tailles). L’archive est lue là où elle se trouve, jamais copiée.
- 🔐 Une archive sécurisée a aussi besoin de place pour l’archive déchiffrée, environ sa propre taille, dans le même dossier de travail, jusqu’à sa décompression.
- ⛔ Espace insuffisant → le contrôle s’arrête avant la décompression, avec le nombre d’octets nécessaires (`no_space`) ; un disque qui se remplit pendant le contrôle l’arrête aussi.
- 📦 Une archive qui, décompressée, dépasse `LIBREFOLIO_BACKUP_MAX_RESTORE_MB` est refusée avec `unpacked_too_large`, avant que rien ne soit décompressé : [Limiter la taille décompressée](../backup_restore/restore_limits.md#restore-size-limit). Pour lever la limite pour une commande, placez `LIBREFOLIO_BACKUP_MAX_RESTORE_MB=0` devant elle :

    ```bash
    # Host
    LIBREFOLIO_BACKUP_MAX_RESTORE_MB=0 pipenv run ./dev.py backup restore <archive>
    
    # Docker
    docker compose exec -e LIBREFOLIO_BACKUP_MAX_RESTORE_MB=0 librefolio python dev.py backup restore <archive>
    ```

    Une limite illisible arrête la commande avant `🔎 Checking … on a copy`, code de sortie `1` : `❌ LIBREFOLIO_BACKUP_MAX_RESTORE_MB: expected a whole number of megabytes, 0 for no limit (backup_restore_unavailable)`.

- 🚦 Une archive à la fois : si un autre contrôle est en cours, `❌ Another archive is being checked (from the web interface or another command): try again when it ends`.
- 🆕 Seul le répertoire de données est nécessaire, sinon `❌ No data directory at <path>`. Comme avec `-o`, un chemin relatif part de la racine du projet.
- 🔗 Gardez comme de vrais dossiers `.restore/` et `.restore/stage/` dans le répertoire de données, et `jobs/` dans le [dossier de travail](../filesystem.md#work-folder) : un lien, ou un fichier, à leur place → `❌ <path> is not a plain folder (a link, or a file): the check needs plain folders in the data and work folders`.

---

## ❌ Refus : ce que signifient les codes {: #dry-run-refusals }

| Code | Pourquoi l’archive est refusée |
| --- | --- |
| `not_a_backup` | Pas un zip, ou un zip sans le manifeste que LibreFolio écrit, par exemple un répertoire de données zippé à la main |
| `password_required` | Une archive sécurisée, et aucun mot de passe : pas de terminal où demander, et ni `--password-file` ni `--password-stdin` |
| `wrong_password` | Le mot de passe n’ouvre pas l’archive sécurisée : ce n’est pas celui avec lequel elle a été créée, ou le début du fichier a été modifié |
| `envelope_damaged` | L’archive sécurisée est endommagée, tronquée, ou a été modifiée après sa création |
| `envelope_unsupported` | L’archive sécurisée vient d’une version plus récente de LibreFolio, ou demande des réglages que celle-ci n’accepte pas : mettez d’abord LibreFolio à jour |
| `instance_key_unreadable`, `instance_key_invalid` | Le fichier fourni avec `--instance-key-file` ne peut pas donner la clé, ou la clé fait moins de 32 caractères : [La clé d’instance d’une autre installation](instance_key.md#backup-restore-instance-key) |
| `archive_unreadable`, `archive_damaged` | Le fichier ne peut pas être lu, ou le zip est endommagé |
| `manifest_newer_format` | Le format de l’archive est plus récent que ce que lit ce LibreFolio : mettez d’abord LibreFolio à jour |
| `manifest_invalid`, `manifest_unreadable`, `manifest_too_large` | Le manifeste est endommagé ou invalide |
| `unexpected_entry`, `missing_entry` | L’archive contient une entrée que le manifeste ne liste pas, ou il lui manque des entrées qu’il liste ; pour la clé d’instance, une entrée que le manifeste n’annonce pas, ou une entrée qu’il annonce et que l’archive n’a pas |
| `duplicate_entry` | Une entrée apparaît deux fois, même lorsque seule la casse de son nom change, ou se trouve là où doit être le dossier d’une autre entrée |
| `not_a_file`, `encrypted_entry`, `unsupported_entry` | Une entrée est un dossier ou un lien, est chiffrée, ou utilise une compression que LibreFolio n’écrit pas |
| `too_many_entries` | L’archive contient plus de 500 000 entrées |
| `checksum_mismatch` | La taille ou le SHA-256 d’une entrée diffère du manifeste : l’archive est endommagée ou a été modifiée |
| `unpacked_too_large` | Décompressée, l’archive dépasserait ce que cette installation accepte pour une restauration, d’après les tailles du manifeste : `LIBREFOLIO_BACKUP_MAX_RESTORE_MB`. Rien n’est décompressé |
| `no_space` | Pas assez d’espace libre pour la copie |
| `stage_failed` | La copie n’a pas pu être écrite : l’erreur affichée juste au-dessus en donne la cause |
| `database_damaged` | La base de données de la sauvegarde échoue au contrôle d’intégrité de SQLite, avant ou après la mise à niveau, SQLite ne peut pas lire son schéma, ou elle contient du texte qui n’est pas en UTF-8 (un autre programme y a écrit, ou elle a été modifiée) |
| `database_foreign_objects` | La base de données de la sauvegarde contient un déclencheur, une vue ou une table virtuelle, que LibreFolio ne crée jamais : elle n’a pas été créée par LibreFolio, ou a été modifiée. Utilisez une autre sauvegarde |
| `manifest_mismatch` | La base de données de la sauvegarde n’est pas celle que décrit son manifeste |
| `revision_missing` | La base de données de la sauvegarde n’enregistre aucune révision de migration |
| `revision_unknown` | La sauvegarde vient d’une version plus récente de LibreFolio, ou pas de celle-ci : mettez LibreFolio à jour, puis vérifiez-la de nouveau |
| `upgrade_failed` | La mise à niveau de la copie a échoué ou a duré plus d’une heure (l’erreur affichée juste au-dessus en donne la cause), ou n’a pas atteint la révision de ce LibreFolio |
| `post_migration_failed` | Une correction post-migration a échoué sur la copie : l’erreur affichée juste au-dessus en donne la cause |
| `head_unknown` | Ce LibreFolio ne peut pas lire ses propres scripts de migration |
