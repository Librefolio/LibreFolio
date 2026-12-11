# 📈 Surveiller LibreFolio : `/api/v1/system/ready` {: #monitoring }

Pointez un outil de supervision comme **Uptime Kuma**, ou un orchestrateur, vers `GET /api/v1/system/ready`, par exemple `http://your-server:6040/api/v1/system/ready` (avec votre `PORT`). Aucune connexion nécessaire ; le code de statut suffit :

- **`200`** : prêt. `{"status": "ready", "checks": {"database": "ok", "migrations": "ok"}, "database_revision": "…", "mode": "normal", "app_version": "…"}`. `database_revision` : la migration de la base de données ; `app_version` : la version en cours d’exécution, la même que celle du `GET /api/v1/system/info` public, si bien qu’un outil de supervision vérifie la version après une mise à jour.
- **`503`** : pas prêt. `status` vaut `not_ready` ; `checks` montre ce qui n’est pas `ok` :

    | Vérification | Valeur | Signification |
    | --- | --- | --- |
    | `database` | `unreachable` | La base de données ne répond pas |
    | `migrations` | `behind` | La base de données est à une migration plus ancienne : une n’a pas été appliquée, ou a échoué |
    | `migrations` | `ahead` | La base de données est à une migration que cette version ne connaît pas : les données viennent d’un LibreFolio plus récent. Utilisez cette version ou une plus récente : [Jamais de retour en arrière](../backup_moving.md#never-backwards) |
    | `migrations` | `unknown` | Impossible de le dire, par exemple pendant que la base de données est `unreachable` |

La réponse ne contient jamais de détails ni de chemins : LibreFolio les écrit dans son propre journal (`docker compose logs librefolio`) sous la forme `Instance not ready`, une fois à chaque changement d’état. `db current` montre la migration de la base de données ([Appliquer les migrations](../cli_tools/database.md#apply-migrations)).
