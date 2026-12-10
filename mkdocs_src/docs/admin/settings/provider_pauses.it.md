# ⏸️ Pause dei provider {: #provider-pauses }

Quando un provider di prezzi o tassi (Yahoo Finance, la Banca centrale europea…) risponde «troppe richieste» (HTTP 429), LibreFolio lo mette in pausa: finché la pausa non termina, nessuna richiesta lo raggiunge, né dallo [scheduler dei dati di mercato](scheduler.md#market-data-scheduler) né da un utente. Una pausa vale per ogni utente e ogni job del server.

Le pause sono attive per impostazione predefinita. `LIBREFOLIO_PROVIDER_COOLDOWN_BASE_SECONDS=0` le disattiva.

**Dove:** **nel file `.env`** (o nell'ambiente del container). Questi sono i valori predefiniti:

```env
LIBREFOLIO_PROVIDER_COOLDOWN_BASE_SECONDS=60
LIBREFOLIO_PROVIDER_COOLDOWN_MAX_SECONDS=3600
```

| Variabile | Predefinito | Cosa fa |
| --- | --- | --- |
| `LIBREFOLIO_PROVIDER_COOLDOWN_BASE_SECONDS` | `60` | La prima pausa, in secondi, raddoppiata a ogni rifiuto consecutivo: un numero intero da `0` a `86400` (un giorno). `0` disattiva le pause. |
| `LIBREFOLIO_PROVIDER_COOLDOWN_MAX_SECONDS` | `3600` | La pausa più lunga raggiunta dal raddoppio, in secondi: un numero intero da `1` a `86400`, non inferiore alla prima pausa mentre le pause sono attive. Un `Retry-After` del provider può comunque chiedere di più, fino a un giorno. |

Riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`.

- Un valore che LibreFolio non può usare non arresta il server: il log contiene un errore ([Nel log](#provider-pauses-log)) e si applicano entrambi i valori predefiniti, 60 e 3600: le pause restano attive.
- Con le pause disattivate, ogni richiesta va di nuovo al provider; lo scheduler considera comunque rinviata una richiesta rifiutata ([sotto](#provider-pauses-effects)).

---

## ⏱️ Quanto dura una pausa {: #provider-pauses-length }

- **Il primo rifiuto** mette il provider in pausa per `LIBREFOLIO_PROVIDER_COOLDOWN_BASE_SECONDS`, 60 secondi per impostazione predefinita.
- **Ogni rifiuto consecutivo** raddoppia la pausa, fino a `LIBREFOLIO_PROVIDER_COOLDOWN_MAX_SECONDS`. Con i valori predefiniti: 2 minuti, poi 4, 8, 16 e 32, poi un'ora a ogni ulteriore rifiuto. Le richieste rifiutate insieme contano come un solo rifiuto.
- **Un `Retry-After`**, quando il provider lo invia, è la pausa minima che LibreFolio applica: rispettata anche oltre la pausa più lunga, fino a un giorno.
- **Un extra casuale** fino al 10 % viene aggiunto a ogni pausa, mai oltre un giorno.
- **Quando una pausa termina**, passa una richiesta per provare il provider; le altre contano ancora come in pausa finché non ha un esito, al massimo per un minuto. Una risposta chiude la serie: il rifiuto successivo riparte dalla prima pausa. Lo stesso vale per un rifiuto che arriva dopo un intervallo più lungo della pausa più lunga dalla fine della pausa precedente.
- **Una pausa vale per l'intero provider**, tranne con il CSS Scraper: un sito che rifiuta mette in pausa solo le pagine di quel sito; gli altri siti vengono comunque letti.

---

## 👀 Chi aspetta e cosa vedi {: #provider-pauses-effects }

| Dove | Durante una pausa |
| --- | --- |
| 🕐 [Scheduler dei dati di mercato](scheduler.md#market-data-scheduler) | Gli asset e le coppie FX di un provider in pausa sono **rinviati**: né aggiornati né falliti, e il loro job è **Parziale**. Il job viene eseguito di nuovo quando termina la prima di quelle pause, o al suo orario regolare se arriva prima. Come lo mostrano **Stato dello scheduler** e il **Log di esecuzione dello scheduler**: [Leggere il log dello scheduler](scheduler.md#read-the-scheduler-log). |
| 💰 Prezzi live, nell'elenco degli asset e nella pagina di un asset | L'ultimo prezzo memorizzato resta, senza nuovi messaggi. Quando ogni asset per cui la pagina effettua la richiesta ha il provider in pausa, la pagina richiede di nuovo da sola solo quando è terminata la prima di quelle pause; finché un provider risponde ancora, l'aggiornamento continua e LibreFolio non chiama quelli in pausa. Dopo un aggiornamento non riuscito, il successivo attende il doppio, e così via fino a dieci minuti, finché uno non funziona di nuovo. |
| 🔌 **Configurazione di prova**, nella finestra dell'asset | ⚠️ *In pausa per troppe richieste fino alle …*, con l'orario in cui termina la pausa; il test viene comunque superato. Vedi [Collegare un provider di prezzi](../../user/assets/create-edit/index.md). |
| 🔎 Ricerca asset | Un provider in pausa non restituisce risultati finché la pausa non termina; gli altri rispondono come al solito. |
| 💱 Tassi di cambio | Un provider in pausa conta come una rotta non riuscita: una coppia con un'altra rotta ottiene lì il suo tasso, come quando una banca centrale non risponde ([Configurazione del provider](../../user/fx/detail/provider.md)). Altrimenti lo scheduler rinvia la coppia, come fa con un asset. |

---

## 💤 In memoria {: #provider-pauses-memory }

- **Ogni processo del server mantiene le proprie pause in memoria.** Un riavvio le dimentica, compreso un deploy. Con più processi del server (`--workers N`), ognuno apprende una pausa da un proprio rifiuto; l'immagine Docker ne esegue uno.

---

## 📋 Nel log {: #provider-pauses-log }

| Livello | Il log dice | Quando |
| --- | --- | --- |
| ⚠️ `warning` | `Provider refused for too many requests: paused`, con `domain` (`asset` o `fx`), `provider`, `scope` (il sito, con il CSS Scraper), `wait_s`, i secondi di pausa previsti, e `retry_after`, l'attesa richiesta dal provider, se presente | Un provider ha rifiutato una richiesta |
| ℹ️ `info` | `Provider answering again after a pause`, con `refusals`, i rifiuti consecutivi precedenti | La prima risposta dopo una pausa |
| ❌ `error` | `Provider pause settings cannot be used: the defaults apply`, con `variable`, `code` (`PROVIDER_COOLDOWN_BASE_INVALID` o `PROVIDER_COOLDOWN_MAX_INVALID`) e `reason` | Una delle due variabili ha un valore che non può essere usato: una volta per processo del server, la prima volta che LibreFolio sta per chiamare un provider |

A livello `DEBUG`, `Provider call skipped: paused after too many requests`, con `wait_s`, contrassegna ogni richiesta che una pausa ha impedito di inviare. Le righe dello scheduler, `Scheduler: current-price refresh` e `Scheduler: history sync`, indicano gli elementi rinviati in `deferred`, con `retry_at`.
