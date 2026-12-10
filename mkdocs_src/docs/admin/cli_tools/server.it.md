# 🖥️ Avviare il server {: #start-the-server }

**Sull'host**, nel terminale del server, cartella di LibreFolio. In Docker il server è il processo principale del contenitore: `docker compose up -d` lo avvia.

```bash
# Avvio standard, un worker
pipenv run ./dev.py server

# Dimensiona i worker in base alle CPU (`auto` e `0` fanno lo stesso)
pipenv run ./dev.py server --workers auto

# Oppure imposta il numero di worker
pipenv run ./dev.py server --workers 4

# Ascolta su un'altra porta (predefinita: PORT da .env, altrimenti 6040)
pipenv run ./dev.py server --port 8080

# Termina qualunque processo che occupi già la porta, poi avvia
pipenv run ./dev.py server --force
```

Il server risponde sulla porta scelta (`PORT` da `.env`, altrimenti 6040).

- 🧮 Più worker servono più richieste contemporaneamente: usali su qualsiasi macchina con più di una CPU. `auto` avvia $\max(1,\ 2\,(n-1))$ worker su $n$ CPU.
- ⏳ Al primo avvio, o quando non sono aggiornati, il server compila l'interfaccia web e questa documentazione: servono alcuni minuti. Se l'interfaccia non viene compilata, il server non si avvia.
- 🔑 Un riavvio disconnette tutti, a meno che `JWT_SECRET` non sia impostato in `.env` ([Configurazione](../configuration/index.md)).
- ⏹️ Ctrl+C ferma il server in modo pulito: `dev.py` gli concede il [tempo di arresto](../configuration_security/shutdown.md#shutdown) più 2 secondi (10 secondi per impostazione predefinita), poi lo termina; un secondo Ctrl+C lo termina subito. Un SIGTERM inviato al solo `dev.py`, per esempio da un supervisore di processi, fa scattare la stessa attesa: `dev.py` lo inoltra al server.

??? note "⚙️ Altre opzioni del server — raramente necessarie"

    | Opzione | Cosa fa |
    | --- | --- |
    | `--host HOST` | Indirizzo su cui ascoltare (predefinito: `HOST` dall'ambiente o da `.env`, altrimenti `0.0.0.0`) |
    | `--data-dir PATH` | Un'altra directory dati per questa esecuzione, al posto di `LIBREFOLIO_DATA_DIR` |
    | `--no-scheduler` | Avvia senza le sincronizzazioni pianificate di prezzi e tassi di cambio |
    | `--rebuild`, `-r` | Ricompila l'interfaccia web anche quando sembra aggiornata |
    | `--debug`, `-d` | Log `DEBUG`, una build di debug dell'interfaccia web e le pagine di documentazione dell'API (`/api/v1/docs`, `/api/v1/redoc`), altrimenti disattivati |

    Forme brevi: `-w` per `--workers`, `-p` per `--port`, `-f` per `--force`. `--test`, `--coverage` e `--no-reload` sono opzioni di sviluppo: `pipenv run ./dev.py server --help` le elenca tutte.
