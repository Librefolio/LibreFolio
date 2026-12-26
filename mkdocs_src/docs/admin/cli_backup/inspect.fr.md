# 🔍 Vérifier une archive {: #check-an-archive }

**Où : n’importe quelle installation**, serveur en cours d’exécution ou arrêté ; elle n’a pas besoin de répertoire de données, sauf pour une archive sécurisée (ci-dessous). Docker : [dans le conteneur](docker.md#backup-docker), avec le chemin du conteneur.

```bash
# Check every entry against the manifest, and show what the archive holds
pipenv run ./dev.py backup inspect /mnt/nas/librefolio/librefolio-backup-20261015-121500.zip

# Faster: compare the entry names with the manifest, without reading the entries
pipenv run ./dev.py backup inspect /mnt/nas/librefolio/librefolio-backup-20261015-121500.zip --no-verify
```

Résultat : le rapport de l’archive, et `✅ Every entry matches the manifest` une fois la taille et le SHA-256 de chaque entrée comparés au manifeste.

- 📋 Le rapport : qui a créé l’archive et quand (`Made by LibreFolio <version> (cli) on <date> UTC`), la révision de migration de la base de données, sa taille et son contrôle d’intégrité, les lignes et les tables, le nombre et la taille des fichiers, si la clé d’instance est incluse.
- 🔐 Une archive sécurisée, reconnue à ses premiers octets quel que soit son nom, demande d’abord le mot de passe, une fois. Le rapport ajoute `Secure backup: decrypted with its password`.
    - Elle est déchiffrée (`🔓 Decrypting <path>`) dans un dossier privé `inspect-…` du [dossier de travail](../filesystem.md#work-folder), en dehors du répertoire de données, supprimé à la fin même si la commande échoue : le répertoire de données est nécessaire, et la place dans le dossier de travail pour l’archive déchiffrée, environ la taille du `.lfbk`.
    - Un dossier laissé par un `inspect` interrompu brutalement (coupure de courant, `kill -9`) est supprimé par l’exécution suivante de `inspect`, ou par le démarrage suivant de LibreFolio, une fois qu’il a une heure : un dossier plus récent peut appartenir à un autre `inspect` encore en cours.
    - Mauvais mot de passe : `❌ The password does not open this backup (wrong_password)` ; `password_required`, `envelope_damaged` et `envelope_unsupported` font partie des [refus d’un contrôle de restauration](dry_run.md#dry-run-refusals).
- ❌ Elle sort avec `1` lorsque des entrées manquent, diffèrent du manifeste ou n’y figurent pas (les cinq premières de chaque type).
- ❌ Elle sort aussi avec `1` lorsque le fichier n’est pas une archive lisible : le message se termine par un code, comme `archive_unreadable` (pas un zip, ou tronqué), `manifest_missing`, `manifest_unknown_format` (pas une sauvegarde LibreFolio) ou `manifest_newer_format` (créée par une version plus récente de LibreFolio : vérifiez-la avec cette version ou une plus récente).

---

## ⚙️ Options {: #inspect-options }

### `--no-verify` {: #inspect-no-verify }

Compare seulement les noms des entrées, sans les lire : `ℹ️ The entry names match the manifest; their contents were not read (--no-verify)`.

**Valeur par défaut** : désactivé : la taille et le SHA-256 de chaque entrée sont comparés au manifeste.

### `--password-file FILE`, `--password-stdin` {: #inspect-password }

Le mot de passe d’une archive sécurisée, depuis les mêmes sources que `create` ([D’où vient le mot de passe](secure.md#secure-password)) ; un `.zip` les ignore.

**Valeur par défaut** : demandé au terminal.

### `--identity-file FILE` {: #inspect-identity }

La clé privée d’une [archive scellée](sealed.md#backup-sealed).

**Valeur par défaut** : aucune.

---

## 🗂️ Ce que contient l’archive {: #what-the-archive-holds }

L’archive reprend l’arborescence du répertoire de données et ne contient que :

| Entrée | Ce que c’est |
| --- | --- |
| `manifest.json` | La description de l’archive, ci-dessous |
| `sqlite/app.db` | La copie de la base de données |
| `custom-uploads/` | Les fichiers téléversés dans l’application |
| `broker_reports/` | Les rapports de courtier |
| `scenario_catalog/` | Vos propres scénarios de stress, si vous en avez ajouté |
| `secrets/instance.key` | Dans une [archive sécurisée](secure.md#backup-secure) uniquement, lorsque LibreFolio a généré la clé d’instance : son texte, hors de la liste de fichiers du manifeste. Une restauration la lit pour rechiffrer les secrets enregistrés, et ne la décompresse jamais |

Tout le reste est exclu :

- `secrets/` (mais `secrets/instance.key` dans une archive sécurisée), `logs/`, `scheduler_state.json`, le dossier `backups/` et le marqueur `.librefolio-production-data` ;
- les fichiers de travail de SQLite à côté de la base de données : `app.db-wal`, `app.db-shm`, `app.db.migrate.lock`, `app.db.post-migration.lock` et les copies `.bak` des [corrections post-migration](../cli_tools/post_migration_fixes.md#post-migration-fixes). La copie de la base de données contient déjà ce qui attendait dans `app.db-wal` ;
- les liens symboliques et les fichiers spéciaux, jamais suivis ni archivés.

!!! warning "🔑 La clé d’instance n’est que dans une archive sécurisée"

    Une archive en clair exclut `secrets/`, avec la [clé d’instance](../configuration_secrets/instance_key.md#instance-key). Sauvegardez-la séparément ([Structure du système de fichiers → Ce qu’il faut sauvegarder](../filesystem.md#what-to-back-up)) et conservez la copie aussi privée que les archives.

    Avant de démarrer LibreFolio sur les données d’une archive en clair, remettez `secrets/` avec elles : sans sa clé, ce que LibreFolio a chiffré ne peut plus être lu.

    Une [archive sécurisée](secure.md#backup-secure) contient la clé générée par LibreFolio, jamais une clé issue de `LIBREFOLIO_INSTANCE_KEY` ou `LIBREFOLIO_INSTANCE_KEY_FILE` : conservez celle-là là où vous l’avez définie. Avec une copie de la clé, une restauration sur une autre installation lit encore les secrets enregistrés d’une archive en clair : [La clé d’instance d’une autre installation](instance_key.md#backup-restore-instance-key).

??? info "📋 `manifest.json` — ce qu’il enregistre"

    - le format, `librefolio-backup`, et sa version ;
    - la version de LibreFolio qui a créé l’archive, comment (`cli` pour cette commande, `ui` pour l’interface web) et quand, en UTC ;
    - la base de données : la révision de migration (Alembic), le résultat du contrôle d’intégrité de SQLite, le nombre de violations de clés étrangères, les lignes de chaque table et les totaux de contrôle du grand livre, les liquidités de chaque courtier dans chaque devise et la quantité de chaque position (une archive créée avant eux n’en a aucun) ;
    - chaque entrée, la base de données en premier, avec chemin, taille et SHA-256 ;
    - si l’archive contient la clé d’instance, et le SHA-256 de cette entrée : seule une archive sécurisée la contient.
