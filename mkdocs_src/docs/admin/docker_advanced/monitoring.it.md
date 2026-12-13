# 📈 Monitorare LibreFolio: `/api/v1/system/ready` {: #monitoring }

Punta un monitor come **Uptime Kuma** o un orchestratore su `GET /api/v1/system/ready`, per esempio `http://your-server:6040/api/v1/system/ready` (con la tua `PORT`). Nessun accesso richiesto; basta il codice di stato:

- **`200`**: pronto. `{"status": "ready", "checks": {"database": "ok", "migrations": "ok"}, "database_revision": "…", "mode": "normal", "app_version": "…"}`. `database_revision`: la migrazione del database; `app_version`: la versione in esecuzione, la stessa del `GET /api/v1/system/info` pubblico, così un monitor verifica la versione dopo un aggiornamento.
- **`503`**: non pronto. `status` è `not_ready`; `checks` mostra ciò che non è `ok`:

    | Controllo | Valore | Significato |
    | --- | --- | --- |
    | `database` | `unreachable` | Il database non risponde |
    | `migrations` | `behind` | Il database è a una migrazione più vecchia: una non è stata applicata, o è fallita |
    | `migrations` | `ahead` | Il database è a una migrazione che questa versione non conosce: i dati vengono da un LibreFolio più recente. Usa quella versione o una più recente: [Mai all'indietro](../backup_moving.md#never-backwards) |
    | `migrations` | `unknown` | Non può dirlo, per esempio mentre il database è `unreachable` |

La risposta non include mai dettagli né percorsi: LibreFolio li scrive nel proprio log (`docker compose logs librefolio`) come `Instance not ready`, una volta per ogni cambio di stato. `db current` mostra la migrazione del database ([Applicare le migrazioni](../cli_tools/database.md#apply-migrations)).
