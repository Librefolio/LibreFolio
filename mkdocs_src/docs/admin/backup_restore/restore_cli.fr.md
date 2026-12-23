# ⌨️ Restaurer depuis la ligne de commande {: #restore-command }

`backup restore` effectue le même contrôle que l'application, affiche le même rapport et vous demande de confirmer ; c'est vous qui choisissez quand redémarrer. Toutes les options et tous les messages : [Restaurer une archive](../cli_backup/restore.md#backup-restore) et [Suivre ou annuler une restauration](../cli_backup/pending.md#backup-pending) dans la section « Outils d'administration CLI : Sauvegardes ».

---

## ♻️ Restaurer une archive {: #restore-cli-steps }

**Dans le terminal du serveur**, là où LibreFolio s'exécute : dans le conteneur avec Docker.

```bash
# 1. Vérifiez l'archive sur une copie, lisez le rapport, puis saisissez « restore » pour confirmer
docker compose exec librefolio python dev.py backup restore /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip

# 2. Redémarrez LibreFolio : son prochain démarrage applique la restauration
docker compose restart librefolio

# 3. Vérifiez comment cela s'est passé
docker compose exec librefolio python dev.py backup pending
```

- 🧪 L'étape 1 ne change encore rien : LibreFolio continue de fonctionner sur ses données, et la restauration attend le prochain démarrage ([Le démarrage après une restauration](next_start.md#next-start)).
- 🖥️ Installation sur l'hôte : `pipenv run ./dev.py backup restore <archive>`, puis arrêtez l'ensemble du serveur et [redémarrez-le](../cli_tools/server.md#start-the-server) : ne redémarrez jamais un seul worker.
- ⚠️ Redémarrez, sans jamais recréer le conteneur : la copie vérifiée attend dans le [dossier de travail](../filesystem.md#work-folder), à l'intérieur du conteneur. `docker compose down` ou un `up -d` qui le recrée perd la copie, et le démarrage enregistre alors la restauration comme annulée (`stage_missing`).
- ⏰ Redémarrez dans les 24 heures : une confirmation plus ancienne expire, et le démarrage laisse les données telles quelles (`stage_expired`).
- ⏳ Une fois LibreFolio relancé, `backup pending` affiche `✅ The last restore was applied on …`. Avant le redémarrage, `backup pending --cancel` supprime la restauration en attente, ainsi que sa copie vérifiée.

---

## 🤖 Dans un script {: #restore-cli-script }

- ✅ `--yes` confirme sans demander de confirmation.
- 🔐 Une sauvegarde sécurisée (`.lfbk`) : `backup restore` demande le mot de passe avant le contrôle, ou le lit avec `--password-file` ou `--password-stdin`, comme le fait `inspect` ([Vérifier une sauvegarde](check.md#check-secure)). Dans un script, utilisez l'une de ces deux options avec `--yes`.

---

<nav class="lf-step-nav" markdown>
[← 2. Vérifier une sauvegarde](check.md){ .lf-step-nav__prev }
[Ce qui suit →](index.md#what-follows){ .lf-step-nav__next }
</nav>
