# 🔎 Opzionale: ricerca web per nuovi asset {: #optional-web-search-for-new-assets }

Quando crei un asset, anche dalla procedura guidata di importazione del broker, e la ricerca propria di un provider non trova nulla,
LibreFolio può trovare la pagina dell'asset con una ricerca web tramite la
libreria [`ddgs`](https://pypi.org/project/ddgs/). È attiva per impostazione predefinita e non viene mai usata per
aggiornamenti dei prezzi.

**Dove**: nel `.env` di LibreFolio: togli il commento a una riga di `.env.example` per cambiarne una. Tutte opzionali. Poi riavvia
LibreFolio. Con Docker Compose, esegui `docker compose up -d`.

| Variabile | Predefinito | Cosa fa |
| --- | --- | --- |
| `LIBREFOLIO_WEB_LINK_FINDER_ENABLED` | `1` | `0` disattiva la ricerca web; la ricerca propria dei provider continua a funzionare. |
| `LIBREFOLIO_WEB_LINK_FINDER_ENGINE` | `ddgs` | `ddgs` non richiede configurazione. `apikey` è riservato a un servizio di ricerca a pagamento e non restituisce ancora risultati. |
| `LIBREFOLIO_WEB_LINK_FINDER_DDGS_REGION` | `wt-wt` | Regione di ricerca. `wt-wt` (mondiale) evita che siti nazionali come Borsa Italiana vengano penalizzati. Esempi: `it-it`, `us-en`. |
| `LIBREFOLIO_WEB_LINK_FINDER_DDGS_BACKEND` | `auto` | Motori che `ddgs` interroga: `auto` li ruota per la copertura più ampia; un elenco come `google,bing,duckduckgo` dà risultati più costanti. |
| `LIBREFOLIO_WEB_LINK_FINDER_TIMEOUT` | `6` | Limite di tempo di una ricerca, in secondi: almeno `1`. Qualsiasi altro valore equivale al valore predefinito. |
| `LIBREFOLIO_WEB_LINK_FINDER_MAX` | `5` | Numero massimo di link restituiti da una ricerca: un numero intero, almeno `1`. Qualsiasi altro valore equivale al valore predefinito. |
| `LIBREFOLIO_WEB_LINK_FINDER_API_KEY` | _vuoto_ | Chiave per il motore `apikey`. `LIBREFOLIO_WEB_LINK_FINDER_API_KEY_FILE` la legge invece da un file: vedi [Segreti](../configuration_secrets/secrets.md#secrets). |

??? tip "🔁 I risultati cambiano tra un tentativo e l'altro — quando un asset noto a volte non viene trovato"

    Con `auto`, ogni ricerca può raggiungere motori diversi, quindi la stessa query può andare meglio o peggio
    da un tentativo all'altro. Riprova una volta, oppure imposta
    `LIBREFOLIO_WEB_LINK_FINDER_DDGS_BACKEND=google,bing,duckduckgo`.
