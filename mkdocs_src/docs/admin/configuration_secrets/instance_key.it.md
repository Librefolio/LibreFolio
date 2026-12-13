# 🗝️ La chiave dell'istanza {: #instance-key }

Un segreto per ogni installazione: LibreFolio ne deriva le proprie chiavi di cifratura. Non c'è nulla da configurare. LibreFolio usa la prima chiave che trova:

1. `LIBREFOLIO_INSTANCE_KEY`, la chiave stessa;
2. `LIBREFOLIO_INSTANCE_KEY_FILE`, un file che la contiene, come un Docker secret;
3. `secrets/instance.key` nella directory dei dati, che LibreFolio crea la prima volta che ne ha bisogno: 43 caratteri casuali, in una cartella e un file che solo l'utente che esegue LibreFolio può aprire (`0700` e `0600`).

**Per fornire una chiave propria**, per esempio nel cloud, dall'ambiente o da un Docker secret anziché dalla directory dei dati. Ogni istanza ha la propria chiave: non condividere mai una chiave tra più istanze.

1. **Da un terminale**, genera la chiave:

    ```bash
    python3 -c "import secrets; print(secrets.token_urlsafe(32))"
    ```

    Ottieni una chiave casuale di almeno 32 caratteri, il minimo. Non usare mai una passphrase: le chiavi che LibreFolio ne deriva sono forti solo quanto la passphrase. Se LibreFolio ha già creato `secrets/instance.key`, non generare nulla: usa il suo contenuto come valore, perché impostare `LIBREFOLIO_INSTANCE_KEY` dove `secrets/instance.key` esiste già cambia la chiave.

2. **In `.env` o nell'ambiente del container**, imposta la chiave, oppure salvala in un file e indica il percorso, come nell'[esempio Docker](secrets.md#secret-files):

    ```env
    LIBREFOLIO_INSTANCE_KEY=<key>
    # or
    LIBREFOLIO_INSTANCE_KEY_FILE=/run/secrets/instance_key
    ```

3. Riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`.

!!! warning "🔑 Non cambiare né eliminare mai la chiave una volta in uso"

    Solo la stessa chiave può leggere di nuovo ciò che è stato cifrato con essa.

    - Esegui il backup di `secrets/` insieme al resto della directory dei dati e mantieni le copie riservate quanto il database: [Backup](../filesystem.md#backup).
    - Una volta che la chiave esiste, LibreFolio non può distinguere un `instance.key` perduto da un primo utilizzo: crea una nuova chiave e ciò che era cifrato con quella vecchia non può più essere letto. Quando ripristini i dati, rimetti `secrets/` insieme a essi prima di avviare di nuovo LibreFolio. Non avviare mai LibreFolio su dati ripristinati senza il relativo `secrets/`.
    - Se LibreFolio ha già creato una nuova chiave: arrestalo, metti la tua copia di `instance.key` al posto di quella nuova e avvialo di nuovo, prima che qualcuno inserisca di nuovo un [segreto di un plugin](plugin_settings.md#plugin-secrets): un segreto inserito con la nuova chiave diventerebbe illeggibile una volta ripristinata quella vecchia.
    - `instance.key` presente ma danneggiata o non accessibile: LibreFolio registra un errore e non la sostituisce mai. Cosa fare: [Controlli all'avvio](../configuration_security/startup_checks.md#startup-checks).

---

## 🔏 Il controllo della chiave {: #instance-key-check }

Accanto alla chiave, LibreFolio conserva un **valore di controllo**: `secrets/instance.key.check` nella directory dei dati (cartella `0700`, file `0600`), una breve impronta della chiave dalla quale non è possibile risalire alla chiave.

A ogni avvio confronta l'impronta della chiave che ha in quel momento con quella memorizzata: differiscono quando si avvia con **una chiave diversa da quella con cui sono stati scritti i dati** (una macchina che ha ricevuto la chiave sbagliata, un file della chiave sostituito con uno nuovo).

```mermaid
flowchart TD
    S([LibreFolio si avvia]) --> A{LIBREFOLIO_INSTANCE_KEY_ACCEPT impostata?}
    A -- sì --> R[Valore di controllo sostituito,<br>avviso nel log]
    A -- no --> F{Valore di controllo memorizzato?}
    F -- sì --> M{Stessa impronta?}
    M -- sì --> OK[ok]
    M -- no --> E[Errore nel log,<br>la scheda Sicurezza lo segnala]
    F -- no --> P{Segreti dei plugin salvati,<br>e la chiave non ne legge nessuno?}
    P -- sì --> E
    P -- no --> W[Valore di controllo scritto]
```

Una volta memorizzato un valore di controllo, solo `LIBREFOLIO_INSTANCE_KEY_ACCEPT` lo sostituisce: senza di essa, una chiave diversa viene solo segnalata.

- **Il primo avvio** scrive il file. Non lo scrive se esistono già segreti dei plugin salvati e la chiave corrente non ne legge nessuno: prenderebbe la chiave sbagliata per quella giusta. Il controllo allora segnala che la chiave non corrisponde finché non rimetti quella giusta.
- **Con una chiave che non corrisponde**: un errore nel log all'avvio e la scheda **Sicurezza** di Impostazioni › Amministrazione lo segnala (il controllo è `platform.instance_key_check`). **L'istanza continua a funzionare**: i tuoi dati non dipendono da questa chiave, solo i segreti dei plugin salvati.

**La soluzione è la chiave giusta.**

1. **In `.env` o nell'ambiente del container** (`LIBREFOLIO_INSTANCE_KEY` o il suo `_FILE`), oppure **nella directory dei dati** (`secrets/instance.key`), rimetti la chiave con cui sono stati scritti i dati.
2. Riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`. Il controllo successivo restituisce `ok`, senza nient'altro da fare.

**Per cambiare davvero la chiave**, per esempio quando decidi che i vecchi segreti sono perduti e i segreti dei plugin vengono inseriti di nuovo:

1. **In `.env` o nell'ambiente del container**, aggiungi, per **un solo avvio**:

    ```env
    LIBREFOLIO_INSTANCE_KEY_ACCEPT=1
    ```

    Valori: `1` o `0`, `true` o `false`, `yes` o `no`, `on` o `off`; qualsiasi altro valore arresta l'avvio, indicando il nome della variabile.

2. Riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`. Quell'avvio sostituisce il valore di controllo memorizzato con quello della chiave che ha e registra un avviso.

3. **Rimuovi la variabile e riavvia di nuovo.** Finché è impostata, ogni avvio accetta qualunque chiave abbia e la protezione non fa nulla; l'avviso viene registrato a ogni avvio, come promemoria.

!!! note "📏 Ciò che il controllo non può vedere"

    - Senza un valore di controllo memorizzato e senza alcun segreto salvato dei plugin non c'è nulla da confrontare: la risposta è `ok`. Il primo avvio di un'istanza la cui chiave era già sbagliata non può essere riconosciuto; da quel momento in poi, il valore memorizzato la protegge.
    - Se i dati tornano senza la loro cartella `secrets/`, il valore viene scritto di nuovo all'avvio successivo; finché manca, sono i segreti dei plugin a decidere.
    - Un valore di controllo che non può essere letto (un problema di permessi, un file danneggiato) non blocca mai un backup: la risposta è `ok` e il log contiene un avviso, una sola volta.
