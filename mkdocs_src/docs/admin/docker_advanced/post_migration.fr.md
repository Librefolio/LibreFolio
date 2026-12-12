# 🩹 Correctifs post-migration {: #post-migration-fixes }

À chaque démarrage, juste après les migrations en attente, le serveur exécute les **correctifs post-migration** : des réparations qu’une migration ne peut pas faire. Ce qu’ils réparent et ce que dit le journal : [Outils en ligne de commande → Correctifs post-migration](../cli_tools/post_migration_fixes.md#post-migration-fixes). Avec Docker :

- le journal est la sortie du conteneur (`./dev.py docker logs` ou `docker compose logs`), aussi enregistrée dans `LibreFolio-data/logs/` ;
- la copie conservée par un correctif en échec se trouve à côté de la base de données, dans `LibreFolio-data/sqlite/`, par exemple `app.db.pre-autoincrement-20261008T101500Z.bak`.

---

## ⏹️ Exécuter les correctifs serveur arrêté {: #running-the-fixes-with-the-server-stopped }

Pour prévisualiser les correctifs, ou en relancer un qui a échoué au démarrage et lire son erreur.
`docker exec` exige le conteneur en cours d’exécution : `docker compose run` remplace plutôt le serveur par votre commande, dans un conteneur ponctuel.

**Où : dossier de `docker-compose.yml`.** Prévisualisez toujours d’abord avec `--dry-run` :

```bash
docker compose stop librefolio
docker compose run --rm librefolio python -m backend.app.db.post_migration --dry-run   # preview: changes nothing
docker compose run --rm librefolio python -m backend.app.db.post_migration             # apply the fixes
docker compose start librefolio
```

Résultat : le script travaille sur la même base de données et le même répertoire de données que le serveur, et indique ce qu’il trouve :

```text
Database: /app/backend/data/prod-docker/sqlite/app.db
Integrity check: ok
Fix autoincrement: would_apply
Orphan broker folder: broker_reports/uploaded/broker_7
```

Chaque correctif est `clean` (rien à faire), `would_apply` (simulation), `applied` ou `failed` ; il liste aussi une sauvegarde conservée, les erreurs et chaque transfert de titres envoyé à un courtier supprimé, avec le coût qu’il prend ou la raison pour laquelle il reste tel quel ([détails](../cli_tools/post_migration_fixes.md#post-migration-fixes)).

Code de sortie `0` quand rien n’a échoué, simulation comprise ; `1` si un correctif, le contrôle d’intégrité ou la conversion de ces transferts a échoué.
