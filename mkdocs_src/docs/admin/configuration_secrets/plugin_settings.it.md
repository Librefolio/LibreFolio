# 🧩 Impostazioni dei plugin {: #plugin-settings }

Un plugin può richiedere impostazioni proprie: la chiave API di una fonte dati a pagamento, una regione, una preferenza. Diversi plugin forniti con LibreFolio hanno impostazioni:

- **preferenze personali**, come la preferenza di ricerca di justETF e Borsa Italiana;
- **impostazioni a livello di istanza** che deve impostare un amministratore: i provider di tassi di cambio Banxico (il token API) e BoK (la chiave API ECOS) non possono funzionare senza una di esse, e CoinGecko richiede una chiave API condivisa e un intervallo di aggiornamento dei prezzi.

Due tipi:

| Tipo | Chi la salva | Chi la legge | Da una variabile d'ambiente |
| --- | --- | --- | --- |
| **A livello di istanza** | solo un amministratore | ogni utente legge un valore in chiaro; di un valore segreto, come una chiave API, sa solo se è impostato | sì: [Le variabili](#plugin-variables) |
| **Personale** | solo quell'utente | solo quell'utente; gli amministratori non lo vedono mai | no |

**Dove modificarle**: in **Impostazioni › Plugin**, una scheda che ogni utente ha: quelle personali sono proprie di ciascun utente, mentre quelle a livello di istanza possono essere modificate solo dagli amministratori (gli altri utenti le vedono in sola lettura).

<div class="screenshot-container" style="max-width: 800px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="plugins" alt="Impostazioni › Plugin per un utente: le impostazioni personali di Borsa Italiana, justETF e CSV generico, ciascuna con il suo badge Configurato, Scarta e Salva"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Nella finestra di dialogo dell'asset, **Configura**, accanto al provider di prezzi scelto, apre lo stesso modulo solo per quel provider. Cosa mostra la scheda, impostazione per impostazione: [Impostazioni dei plugin](../../user/settings/plugins/index.md) nel manuale utente.

I plugin che hanno impostazioni, con le chiavi delle relative impostazioni, sono elencati da `GET /api/v1/settings/plugins` a qualsiasi utente autenticato.

---

## 🏷️ Le variabili {: #plugin-variables }

**Dove**: in `.env` o nell'ambiente del container, come le altre opzioni; solo per le impostazioni a livello di istanza. Il nome della variabile:

```text
LIBREFOLIO_PLUGIN_<KIND>_<PLUGIN CODE>_<SETTING KEY>
```

- `<KIND>` è la famiglia del plugin: `ASSET` per un provider di prezzi, `FX` per un provider di tassi di cambio, `BRIM` per un plugin di importazione da broker, `ENRICHER` per un arricchitore. Solo le impostazioni a livello di istanza hanno una variabile, quindi una famiglia con sole impostazioni personali (uno strumento) non ne ha.
- Un *gruppo condiviso* di impostazioni, letto da più di un plugin, usa `GROUP` come tipo e il nome del gruppo come codice: la chiave CoinGecko, condivisa dal provider di prezzi e dall'arricchitore, è `LIBREFOLIO_PLUGIN_GROUP_COINGECKO_API_KEY`.
- Tutto in maiuscolo; ogni carattere diverso da una lettera o da una cifra diventa `_`. L'impostazione `api_key` del provider di prezzi `my_provider`:

    ```env
    LIBREFOLIO_PLUGIN_ASSET_MY_PROVIDER_API_KEY=<value>
    ```

- Ogni variabile ha anche una forma `_FILE`: il percorso di un file che contiene il valore, come un Docker secret, letto come in [Segreti nei file](secrets.md#secret-files). Un file che non può essere letto non arresta mai il server: vedi [sotto](#plugin-variable-lock).
- Per un'impostazione segreta, un plugin può anche accettare un altro nome proprio per la variabile. Se entrambi sono impostati, prevale il nome indicato sopra.

Poi riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`.

---

## 🔒 Una variabile blocca l'impostazione {: #plugin-variable-lock }

Finché la sua variabile è impostata, un'impostazione prende il valore da lì e nessuno può cambiarla dall'interno di LibreFolio: un salvataggio viene rifiutato (`LOCKED_BY_ENV`) e un valore salvato in precedenza viene ignorato finché non rimuovi la variabile e riavvii.

**Impostazioni › Plugin** mostra l'impostazione in sola lettura; per un'impostazione segreta mostra solo *Impostato*: *Impostato dalla variabile del server* e il nome della variabile per gli amministratori, *Impostato dal server* per gli altri utenti.

**Un valore sbagliato**, cioè un valore che l'impostazione non accetta, oppure un `_FILE` che non può essere letto, blocca comunque l'impostazione e il plugin risulta quindi non configurato: LibreFolio rifiuta ogni richiesta che lo riguarda, anche quando l'impostazione è facoltativa, finché non correggi la variabile. Non effettua mai un fallback sul valore salvato né sul valore predefinito del plugin.

- Nel log, un avviso una volta per processo del server: `Plugin setting variable invalid: the plugin is not configured until it is fixed`, con la variabile e il motivo, mai il valore.
- In **Impostazioni › Plugin**, il badge del plugin riporta **Da configurare** e l'impostazione indica che la sua variabile non è valida.

Correggi il valore **in `.env` o nell'ambiente del container**, poi riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`.

---

## 🔐 Segreti salvati e chiave dell'istanza {: #plugin-secrets }

Un'impostazione salvata all'interno di LibreFolio è conservata nel database. Una di tipo segreto viene prima cifrata (AES-256-GCM) con una chiave derivata dalla [chiave dell'istanza](instance_key.md#instance-key) e non viene mai più mostrata, nemmeno a chi l'ha salvata: **Impostazioni › Plugin** indica solo se è impostata, *Impostato il* e la data in cui è stata salvata.

Un valore fornito da una variabile, segreto o no, non viene mai salvato nel database.

**Se la chiave dell'istanza cambia**, i segreti salvati non possono più essere letti. LibreFolio li conserva, li segnala come illeggibili e non usa mai un valore sbagliato. La scheda lo indica sotto ciascuno: *Salvato, ma la chiave di questa istanza non può leggerlo. Se un amministratore può rimettere la vecchia chiave, è questa la prima cosa da fare; altrimenti inseriscilo di nuovo.*

Dal primo avvio dopo il cambiamento, e a ogni avvio finché non vengono inseriti di nuovo o non torna la vecchia chiave, il log contiene un errore che conta quelli a livello di istanza, se ce ne sono: [Controlli all'avvio](../configuration_security/startup_checks.md#startup-checks).

| Situazione | Cosa fare |
| --- | --- |
| Hai ancora la vecchia chiave | Rimettila, prima che qualcuno inserisca di nuovo i segreti ([La chiave dell'istanza](instance_key.md#instance-key) spiega perché). |
| Non ce l'hai più | Inserisci di nuovo ogni segreto in **Impostazioni › Plugin**. |
| Vuoi trasferirli in un'altra installazione, che mantiene la propria chiave | **Da un terminale, su quell'installazione**, ripristina un backup con la vecchia chiave: `backup restore` con `--instance-key-file` li ricifra con la chiave di quell'installazione ([La chiave dell'istanza di un'altra installazione](../cli_backup/instance_key.md#backup-restore-instance-key)). |

**Se `secrets/instance.key` è danneggiata o non accessibile**, LibreFolio si avvia comunque, con un errore dai [controlli all'avvio](../configuration_security/startup_checks.md#startup-checks); una chiave impostata da te che non può essere usata fa invece arrestare l'avvio. Finché non la correggi:

- ogni segreto salvato viene segnalato come illeggibile e i plugin funzionano senza di essi: un plugin che ne richiede uno risponde che non è configurato;
- i segreti forniti da variabili continuano a funzionare;
- un nuovo segreto non può essere salvato: la scheda risponde *I segreti non possono essere salvati: la chiave di questa istanza non può essere usata (vedi i controlli di configurazione).*, e nulla di quel salvataggio viene scritto;
- il log contiene un errore in più, la prima volta che ciascun processo del server ha bisogno di un segreto salvato: `Plugin secrets unreadable: the instance key cannot be used (see the configuration checks)`.

Correggi il file **nella directory dei dati** oppure ripristinalo da un backup: i segreti salvati tornano. Una nuova chiave non li fa tornare: bisognerebbe inserirli di nuovo.

!!! warning "🗄️ Il database e la chiave nella stessa cartella"

    Il database (`sqlite/app.db`) e la chiave dell'istanza generata da LibreFolio (`secrets/instance.key`) si trovano nella stessa [directory dei dati](../filesystem.md): chiunque ottenga entrambi, la cartella stessa o una sua copia, può leggere ogni segreto salvato.

    - Mantieni privata la directory dei dati e ogni sua copia.
    - Meglio ancora, fornisci la chiave dell'istanza da un archivio di segreti, con `LIBREFOLIO_INSTANCE_KEY_FILE` (un Docker secret) o `LIBREFOLIO_INSTANCE_KEY`: in questo modo LibreFolio non la scrive mai nella directory dei dati. Se `secrets/instance.key` esiste già, usa il suo contenuto come valore ([La chiave dell'istanza](instance_key.md#instance-key)): un'altra chiave renderebbe illeggibili i segreti salvati.
