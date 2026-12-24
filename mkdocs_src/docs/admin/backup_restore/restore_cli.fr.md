# ⌨️ Restaurer depuis la ligne de commande {: #restore-command }

`backup restore` effectue le même contrôle que l'application, affiche le même rapport et vous demande de confirmer. Ensuite LibreFolio redémarre pour appliquer la restauration, et la commande dit comment elle s'est terminée. Toutes les options et tous les messages : [Restaurer une archive](../cli_backup/restore.md#backup-restore) et [Suivre ou annuler une restauration](../cli_backup/pending.md#backup-pending) dans la section « Outils d'administration CLI : Sauvegardes ».

---

## ♻️ Restaurer une archive {: #restore-cli-steps }

**Dans le terminal du serveur**, là où LibreFolio s'exécute : dans le conteneur avec Docker.

```bash
# Vérifiez l'archive sur une copie, lisez le rapport, puis saisissez « restore » : LibreFolio redémarre et l'applique
docker compose exec librefolio python dev.py backup restore /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip
```

- 🧪 Tant que vous n'avez pas saisi `restore`, rien ne change : LibreFolio continue de fonctionner sur ses données.
- 🧹 Si la sauvegarde de sécurité risque d'avoir besoin de la place de sauvegardes conservées sur le serveur, la commande les liste et vous demande d'abord de saisir `delete` ([`--allow-removing-backups`](../cli_backup/restore.md#restore-allow)).
- 🛑 Ensuite tout le monde est arrêté le temps du redémarrage, puis se reconnecte ([Le démarrage après une restauration](next_start.md#next-start)).
- 🏁 La commande attend l'issue, cinq minutes au plus : `✅ The restore was applied`, ou la raison pour laquelle elle n'a pas été appliquée ([Comment elle se termine](../cli_backup/restore.md#restore-outcomes)). `backup pending` la redit chaque fois que vous en avez besoin.
- 🖥️ Installation sur l'hôte : `pipenv run ./dev.py backup restore <archive>`.
- ⏹️ Si LibreFolio est arrêté, la restauration attend son prochain démarrage, 24 heures au plus : après cela, le démarrage laisse les données telles quelles (`stage_expired`). D'ici là, `backup pending --cancel` la supprime.
- ⚠️ Ne recréez jamais le conteneur pendant qu'une restauration attend : la copie vérifiée est dans le [dossier de travail](../filesystem.md#work-folder), à l'intérieur du conteneur. `docker compose down` ou un `up -d` qui le recrée perd la copie, et le démarrage enregistre la restauration comme annulée (`stage_missing`).

---

## 🤖 Dans un script {: #restore-cli-script }

- ✅ `--yes` confirme sans demander de confirmation : LibreFolio redémarre aussitôt, pour tout le monde. Le [code de sortie](../cli_backup/restore.md#restore-outcomes) dit comment elle s'est terminée.
- 🧹 `--yes` seul n'autorise jamais à supprimer des sauvegardes : lorsque la sauvegarde de sécurité a besoin de leur place à coup sûr, rien n'est restauré ; lorsqu'elle risque seulement d'en avoir besoin, la restauration continue et reste en attente si la place ne suffit pas. Ajoutez [`--allow-removing-backups`](../cli_backup/restore.md#restore-allow) pour l'autoriser.
- 🔐 Une sauvegarde sécurisée (`.lfbk`) : `backup restore` demande le mot de passe avant le contrôle, ou le lit avec `--password-file` ou `--password-stdin`, comme le fait `inspect` ([Vérifier une sauvegarde](check.md#check-secure)). Dans un script, utilisez l'une de ces deux options avec `--yes`.

---

<nav class="lf-step-nav" markdown>
[← 2. Vérifier une sauvegarde](check.md){ .lf-step-nav__prev }
[Ce qui suit →](index.md#what-follows){ .lf-step-nav__next }
</nav>
