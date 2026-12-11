# 💾 Sauvegarde de la base de données {: #3-database-backup }

La base de données se trouve dans `LibreFolio-data/`, à côté de `docker-compose.yml` : un bind mount lisible depuis l’hôte, sans `docker cp`.

!!! warning "Ne copiez pas `app.db` depuis un conteneur en cours d’exécution"

    SQLite fonctionne en **mode WAL** (`PRAGMA journal_mode=WAL`) : les transactions récentes sont dans `app.db-wal`, si bien qu’un `cp` de `app.db` seul, serveur en marche, peut donner une sauvegarde incohérente ou périmée. Utilisez l’une des procédures ci-dessous.

La méthode recommandée est une archive de sauvegarde, l’option C : une copie cohérente de la base de données et des fichiers, faite pendant que LibreFolio continue de fonctionner. Les options A et B ne copient que la base de données.

**Où : sur l’hôte, dossier de `docker-compose.yml`.**

**Option A — Arrêter le conteneur, puis copier** (LibreFolio s’arrête le temps de la copie) :

```bash
#!/bin/bash
docker compose stop librefolio
cp ./LibreFolio-data/sqlite/app.db /path/to/backups/app.db-$(date +%F)
docker compose start librefolio
```

**Option B — Sauvegarde en ligne avec la CLI SQLite** (sans interruption ; exige `sqlite3` sur l’hôte) :

```bash
#!/bin/bash
sqlite3 ./LibreFolio-data/sqlite/app.db ".backup '/path/to/backups/app.db-$(date +%F)'"
```

`.backup` utilise l’API de sauvegarde en ligne de SQLite, sûre avec une base WAL active.

**Option C — `backup create`** (recommandée), sans arrêt ni `sqlite3` sur l’hôte. Dans le conteneur, depuis le dossier de `docker-compose.yml` :

```bash
docker compose exec librefolio python dev.py backup create
```

Résultat : une copie cohérente de la base de données, des fichiers téléversés, des rapports de courtiers et des scénarios de stress dans une seule archive, dans son propre dossier de `LibreFolio-data/backups/`, serveur en marche ([Sauvegarder avec Docker](../cli_backup/docker.md#backup-docker)).

Une archive en clair omet `secrets/`, qui contient la clé d’instance : sauvegardez ce dossier comme l’explique [Ce qu’il faut sauvegarder](../filesystem.md#what-to-back-up). Une [archive sécurisée](../backup_restore/secure.md#secure), avec `--encrypt`, contient la clé, chiffrée avec votre mot de passe.

Liste complète de ce qui vaut la peine d’être sauvegardé (fichiers téléversés, rapports d’origine des courtiers) : [Organisation du système de fichiers](../filesystem.md).

Fichiers que vous pouvez trouver à côté de la base de données :

| Fichier | Que faire |
| --- | --- |
| `app.db.pre-<fix>-<UTC time>.bak` | Copie conservée par un [correctif post-migration](post_migration.md#post-migration-fixes) en échec : supprimez-la quand vous n’en avez plus besoin |
| `app.db.post-migration.lock` | Fichier de verrou vide des [correctifs post-migration](post_migration.md#post-migration-fixes), réutilisé à chaque démarrage. Laissez-le : le supprimer pendant le démarrage du serveur pourrait faire se chevaucher deux exécutions |
