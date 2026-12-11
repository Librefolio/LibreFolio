# 🚚 Utiliser une archive sur une autre installation {: #use-an-archive-on-another-installation }

[`backup restore`](restore.md#backup-restore) restaure une archive sur l’installation où vous l’exécutez, avec les `secrets/` de cette installation. Pour démarrer à la main une autre installation sur les données d’une archive, avec les `secrets/` de l’installation qui l’a créée, par exemple lorsque vous déplacez LibreFolio :

1. **Installation qui reçoit les données, terminal** : d’abord, vérifiez l’archive avec `backup restore <archive> --dry-run` ([Essayer une restauration sur une copie](dry_run.md#backup-restore-dry-run)) : sans rien changer, elle vous dit si ce LibreFolio accepte l’archive, quelles migrations il appliquera et avec quels administrateurs vous vous connecterez. Ensuite, **arrêtez LibreFolio**.
2. **Répertoire de données vide** (`LibreFolio-data/` avec Docker Compose) : s’il contient quoi que ce soit, déplacez-le d’abord : rien des anciennes données ne doit se mélanger à celles de l’archive, pas même les fichiers `app.db-wal` et `app.db-shm` de SQLite. **Décompressez l’archive** à cet endroit ; une archive sécurisée est d’abord déchiffrée en son zip ([Déchiffrer une archive sécurisée](secure.md#backup-decrypt)).
3. **`secrets/` dans le répertoire de données** : remettez-le à partir de la copie sauvegardée séparément. Le zip d’une archive sécurisée avec la clé apporte déjà `secrets/instance.key` : donnez au dossier le mode `0700` et au fichier `0600` (`chmod`), sinon le journal de démarrage affiche un avertissement.
4. **Démarrez LibreFolio**, la version qui a créé l’archive ou une plus récente : les migrations en attente s’exécutent d’elles-mêmes au démarrage.

Bon à savoir :

- ⛔ LibreFolio ne rétrograde jamais une base de données : une archive d’une version plus récente nécessite cette version ou une plus récente, et une version plus ancienne ne démarre pas sur elle. `backup inspect` affiche la version qui a créé l’archive ; `backup restore --dry-run` la refuse avec `revision_unknown`.
- 🧹 Le `manifest.json` laissé à la racine du répertoire de données est inoffensif : vous pouvez le supprimer.
- 👤 Avec Docker, le conteneur attribue le répertoire de données à son utilisateur à chaque démarrage : le propriétaire des fichiers décompressés importe peu. Sur une installation hôte, décompressez en tant qu’utilisateur qui exécute LibreFolio.
- 🗝️ La clé d’une archive sécurisée ne fonctionne que là où ni `LIBREFOLIO_INSTANCE_KEY` ni `LIBREFOLIO_INSTANCE_KEY_FILE` ne sont définies : une clé définie là-bas l’emporte sur `secrets/instance.key`.
- ⛔ Ne la mettez jamais à la place d’une clé déjà utilisée : ce qui a été enregistré avec cette clé deviendrait illisible. Une installation avec sa propre clé reprend l’archive avec [`backup restore`](restore.md#backup-restore), qui rechiffre les secrets enregistrés.
