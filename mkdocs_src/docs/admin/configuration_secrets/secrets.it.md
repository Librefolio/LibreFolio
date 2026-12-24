# 🔐 Segreti {: #secrets }

**Dove**: nel file `.env` di LibreFolio oppure nell'ambiente del container (blocco `environment:` di `docker-compose.yml`). Ogni segreto può anche essere letto da un file, tramite la sua variabile `_FILE` ([Segreti nei file](#secret-files)). Trattali con la stessa riservatezza del database.

| Segreto | Da un file | Che cos'è |
| --- | --- | --- |
| `JWT_SECRET` | `JWT_SECRET_FILE` | La chiave che firma le sessioni di accesso, nelle [opzioni principali](../configuration/index.md). |
| `LIBREFOLIO_INSTANCE_KEY` | `LIBREFOLIO_INSTANCE_KEY_FILE` | La [chiave dell'istanza](instance_key.md#instance-key). Se non impostata, LibreFolio ne crea una nella directory dei dati. |
| `LIBREFOLIO_WEB_LINK_FINDER_API_KEY` | `LIBREFOLIO_WEB_LINK_FINDER_API_KEY_FILE` | La chiave di un servizio di ricerca a pagamento, per il motore `apikey` della [ricerca web](../configuration_accounts/web_search.md#optional-web-search-for-new-assets). |
| `LIBREFOLIO_SMTP_PASSWORD` | `LIBREFOLIO_SMTP_PASSWORD_FILE` | La password del server SMTP che invia le email di LibreFolio: [Email](../email/index.md). |
| `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` | `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN_FILE` | Il token del link di configurazione dell'amministratore iniziale: [L'amministratore iniziale](../configuration_accounts/initial_admin.md#initial-admin). |
| `LIBREFOLIO_OIDC_CLIENT_SECRET` | `LIBREFOLIO_OIDC_CLIENT_SECRET_FILE` | Il segreto del client di LibreFolio presso il tuo provider di accesso: [SSO](../configuration_accounts/sso.md#librefolio-oidc-client-secret). |

Un plugin può avere segreti propri, come la chiave API di una fonte dati a pagamento: [Impostazioni dei plugin](plugin_settings.md#plugin-settings).

---

## 📄 Segreti nei file {: #secret-files }

Aggiungi `_FILE` al nome del segreto e indica il percorso di un file che lo contiene, per esempio `/run/secrets/jwt_secret`. È così che Docker e Kubernetes passano i loro segreti: il segreto resta fuori da `.env` e fuori dall'ambiente del container.

Regole del file:

- Il segreto è il testo del file, senza le interruzioni di riga finali e senza il byte order mark che alcuni editor di Windows inseriscono all'inizio. Qualsiasi altro spazio conta, anche all'inizio e alla fine.
- Un percorso relativo parte dalla cartella del progetto.
- Un segreto o la sua variabile `_FILE` vuoti o composti solo da spazi contano come non impostati: uno spazio accidentale non viene mai usato come chiave.
- Imposta uno dei due. Se sono impostati entrambi, prevale la variabile stessa, il file viene ignorato e il log di avvio contiene un [avviso](../configuration_security/startup_checks.md#startup-checks).
- `.env` funziona sia con `./dev.py` sia con Docker Compose (`env_file: .env`): entrambi inseriscono i suoi valori nell'ambiente, dove LibreFolio li legge.

Se il file non fornisce il segreto:

| Variabile | Quando viene letta | Se il file non fornisce il segreto |
| --- | --- | --- |
| `JWT_SECRET_FILE`, `LIBREFOLIO_INSTANCE_KEY_FILE`, `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN_FILE` | all'avvio | **Il server si arresta all'avvio.** L'errore indica il nome della variabile e il percorso, mai il segreto. Questo vale per un file mancante, non leggibile, vuoto o composto solo da spazi e interruzioni di riga, che non sia testo UTF-8 o che sia più grande di 64 KiB. |
| `LIBREFOLIO_OIDC_CLIENT_SECRET_FILE` | all'avvio, solo quando `LIBREFOLIO_OIDC_ISSUER` è impostato | **Il server si arresta all'avvio**, come sopra. |
| `LIBREFOLIO_WEB_LINK_FINDER_API_KEY_FILE` | solo quando una ricerca usa il motore `apikey` | Il server non si arresta: la ricerca prosegue senza la ricerca web, con un avviso nel log (`web_link_finder: …; disabling`); la ricerca propria dei provider continua a funzionare. |
| `LIBREFOLIO_SMTP_PASSWORD_FILE` | solo quando `LIBREFOLIO_SMTP_HOST` è impostato | Il server non si arresta: l'email resta disattivata, con un errore nel log (`Email configuration cannot be used: email stays off`). |

??? example "🐳 Un Docker secret con Docker Compose"

    1. **Da un terminale, nella cartella di `docker-compose.yml`**, salva una nuova chiave in un file:

        ```bash
        python3 -c "import secrets; print(secrets.token_urlsafe(64))" > jwt_secret.txt
        ```

        Ottieni `jwt_secret.txt` accanto a `docker-compose.yml`.

    2. **Da un terminale**, rendi il file leggibile all'utente dell'immagine, `1000:1000` per quella ufficiale ([Docker avanzato](../docker_advanced/index.md)):

        ```bash
        sudo chown 1000:1000 jwt_secret.txt
        sudo chmod 600 jwt_secret.txt
        ```

        Compose monta il file nel container così com'è sull'host, proprietario e permessi inclusi: se l'utente dell'immagine non può leggerlo, il server si arresta all'avvio con `cannot be read` per il file.

    3. **In `docker-compose.yml`**, aggiungi le righe contrassegnate e lascia il resto del servizio com'è:

        ```yaml
        services:
          librefolio:
            environment:
              - LIBREFOLIO_DATA_DIR=/app/backend/data/prod-docker
              - HOST=0.0.0.0
              - JWT_SECRET_FILE=/run/secrets/jwt_secret  # added
            secrets:                                     # added
              - jwt_secret                               # added
        secrets:                                         # added
          jwt_secret:                                    # added
            file: ./jwt_secret.txt                       # added
        ```

    4. **In `.env`**, se una riga assegna un valore a `JWT_SECRET`, rimuovila: vincerebbe sul file. Una riga `JWT_SECRET=` vuota non causa problemi.

    5. Riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`.

    I file di `LIBREFOLIO_INSTANCE_KEY_FILE`, `LIBREFOLIO_WEB_LINK_FINDER_API_KEY_FILE` e `LIBREFOLIO_SMTP_PASSWORD_FILE` vengono montati allo stesso modo; il comportamento di ciascuna variabile quando il file non fornisce il segreto è illustrato nella tabella in [Segreti nei file](#secret-files).
