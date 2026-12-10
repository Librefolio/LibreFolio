# ⌨️ Restaurer depuis la ligne de commande {: #restore-command }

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
- 🖥️ Installation sur l'hôte : `pipenv run ./dev.py backup restore <archive>`, puis arrêtez tout le serveur et [redémarrez-le](../cli_tools/server.md#start-the-server) : jamais un seul worker.
- ⏳ Une fois LibreFolio redémarré, `backup pending` indique `✅ The last restore was applied on …`. Avant le redémarrage, `backup pending --cancel` abandonne la restauration en attente, avec sa copie vérifiée.
- 🤖 Dans un script, `--yes` confirme sans demander.
- 🔐 Sauvegarde sécurisée (`.lfbk`) : `backup restore` demande le mot de passe avant la vérification, ou le lit avec `--password-file` ou `--password-stdin`, comme le fait `inspect` ([Vérifier une sauvegarde](check.md#check)) : dans un script, l'une des deux options avec `--yes`.
- 📖 Plus d'informations : [Restaurer une archive](../cli_backup/restore.md#backup-restore) et [Suivre ou annuler une restauration](../cli_backup/pending.md#backup-pending) dans Outils d’administration en ligne de commande : sauvegardes.
