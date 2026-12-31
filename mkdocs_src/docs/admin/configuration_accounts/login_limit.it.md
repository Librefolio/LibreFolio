# 🚦 Accessi falliti {: #login-limit }

Quando gli accessi continuano a fallire, LibreFolio smette di controllare le password per un po': nessuno può provare password su
password finché una non funziona. Il limite è attivo a meno che tu non lo disattivi.

| Limite | Oltre il limite |
| --- | --- |
| 10 accessi falliti ogni 15 minuti con lo stesso nome utente o indirizzo email dallo stesso indirizzo, indipendentemente dal fatto che un account lo possieda | Ogni accesso con quel nome utente o indirizzo email da quell'indirizzo viene rifiutato, password corretta inclusa, finché non sono passati 15 minuti dal fallimento più vecchio. Da un altro indirizzo si accede ancora, quindi nessuno può bloccare un utente solo conoscendo la sua email. |
| 50 accessi falliti ogni 15 minuti dallo stesso indirizzo, a prescindere dal nome utente o indirizzo email usati; un indirizzo IPv6 viene contato per il suo /64, il blocco che un abbonato di solito possiede. Non vengono contati gli accessi che arrivano attraverso un proxy di cui LibreFolio non si fida, su un indirizzo locale: vedi *Dietro un reverse proxy* sotto | Ogni accesso da quell'indirizzo viene rifiutato, per qualsiasi account, finché non sono passati 15 minuti dal fallimento più vecchio. |

Ogni accesso incontra il limite prima della sua password:

```mermaid
flowchart LR
    A[Accesso] --> B{Oltre un limite?}
    B -- sì --> C[Rifiutato:<br>non contato]
    B -- no --> D{Password corretta?}
    D -- no --> E[Fallimento contato]
    D -- sì --> F[Accesso eseguito:<br>i suoi fallimenti cancellati]
```

Un accesso rifiutato non viene nemmeno controllato, quindi bussare di nuovo non allunga l'attesa e non dice se la password
era corretta.

**Cosa vede l'utente**: la pagina di accesso dice *Troppi tentativi di accesso: attendi qualche minuto e riprova.*
L'attesa è al massimo di 15 minuti. La risposta è la stessa che l'account esista o no: il limite non
rivela quali account esistono.

**Cosa conta come fallimento**:

- una password errata, oppure un nome utente o indirizzo email che nessun account ha;
- **una password attuale errata** in **Cambia password**, o quando un utente cambia il proprio indirizzo email nella
  scheda Profilo ([Profilo](../../user/settings/profile/index.md)): conta come un accesso fallito con il nome utente
  dell'account, dallo stesso indirizzo.

    Quindi 10 password attuali errate bloccano anche l'accesso con quel nome utente da quell'indirizzo,
    e gli accessi falliti con il nome utente da un indirizzo bloccano da lì quei due controlli: **Cambia password**
    e la scheda Profilo dicono allora *Troppe password errate: attendi qualche minuto e riprova.*

    Eliminare il proprio account non richiede password: non c'è nulla da limitare lì;
- **una password errata in Invia di nuovo il link**: nella pagina di accesso, un account in attesa della verifica
  email riceve **Invia di nuovo il link**, che controlla il nome utente o indirizzo email e la password come fa un
  accesso ([Verifica email](../email_flows/verification.md#verification)).

    Conta come un accesso fallito con ciò che è stato digitato, dallo stesso indirizzo; oltre il limite, viene rifiutato
    prima che la password sia controllata, e la pagina indica tra quanti minuti riprovare.

    La password corretta cancella i fallimenti di ciò che è stato digitato da quell'indirizzo, come fa un
    accesso riuscito. Si applicano comunque i suoi limiti
    ([Limiti delle email di verifica](../email_flows/verification_limits.md#verification-limits)).

**Cosa non conta**:

- la password corretta di un account disattivato, o di uno ancora in attesa della verifica email: né un
  fallimento né un successo;
- un accesso che il limite rifiuta: non viene contato e la sua password non viene nemmeno controllata, quindi riprovare non
  allunga l'attesa;
- i link di invito e di reimpostazione della password: i loro token sono lunghi valori casuali che nessuno può indovinare, e un limite
  per indirizzo potrebbe rifiutarli a ogni utente dietro lo stesso router.
  **Password dimenticata?** non chiede alcuna password e ha limiti propri: vedi
  [Password dimenticate](../email_flows/forgot_password.md#forgot-password).

**Come vengono contati**:

- **un accesso riuscito** cancella i fallimenti del nome utente o dell'indirizzo email usato dal proprio indirizzo:
  non quelli dello stesso nome utente da altri indirizzi, né quelli dell'indirizzo;
- **il nome utente e l'indirizzo email contano separatamente**, anche per un solo account: chi tenta di indovinare la sua password
  ottiene, da ciascun indirizzo, 10 tentativi con il nome utente e 10 con l'indirizzo email ogni 15 minuti, sempre entro i 50 di
  quell'indirizzo. Le maiuscole da A a Z non contano: `Alice` e `alice` condividono un solo conteggio;
- **l'attesa è in tempo reale**: continua mentre il server è spento o la macchina è in sospensione, e un riavvio non la interrompe;
- **un solo conteggio per l'intera istanza**, anche con più processi del server (`./dev.py server --workers N`).

??? info "Se la data del server cambia"

    L'attesa segue la data del server. Quando la data torna indietro, un'attesa in corso ricomincia da quel momento:
    15 minuti al massimo. Quando va avanti, l'attesa finisce prima.

**Dietro un reverse proxy**, l'indirizzo che conta è quello del visitatore, come lo legge LibreFolio.

Informa LibreFolio
del tuo proxy, elencandolo in `FORWARDED_ALLOW_IPS` o indicando l'header che imposta in
`LIBREFOLIO_CLIENT_IP_HEADER`: dove e come, in [L'indirizzo del visitatore](../connection_proxy/visitor_address.md#client-address).
Fino ad allora, LibreFolio vede ogni visitatore con l'indirizzo del proxy, e ciò che accade dipende da dove si trova il
proxy:

- **Un proxy su un indirizzo locale** (una rete Docker, la tua rete o la tua VPN), come un container proxy davanti
  all'immagine Docker, la configurazione abituale. I suoi accessi restano fuori dal limite per indirizzo, così che 50 accessi
  falliti da chiunque non possano causare il rifiuto di ogni accesso. Il log contiene un [avviso](#untrusted-proxy-warning).

    Il limite per nome utente o indirizzo email li conta comunque, come un solo conteggio per tutti quelli dietro il proxy: 10
    accessi falliti con un nome utente lo rifiutano a tutti quelli dietro il proxy, non solo a chi accede da un indirizzo
    proprio.

- **Un proxy su un indirizzo pubblico**, come una CDN. Ogni visitatore condivide l'indirizzo del proxy e il suo conteggio: 50
  accessi falliti da chiunque rifiutano ogni accesso attraverso il proxy, password corrette incluse, per un massimo di 15 minuti.

## ⚠️ L'avviso del proxy non attendibile {: #untrusted-proxy-warning }

Una volta per processo del server, la prima volta che una richiesta attraverso un proxy su un indirizzo locale incontra un limite per indirizzo:

`Requests come through a reverse proxy that LibreFolio does not trust: the limits per client address skip them. List the proxy in FORWARDED_ALLOW_IPS, or name the header it sets in LIBREFOLIO_CLIENT_IP_HEADER`

## 🔓 Disattivarlo {: #login-limit-off }

Solo per un'istanza di test, i cui test automatizzati accedono di proposito in modo errato:
chiunque può quindi provare password senza pause.

**Dove**: nel `.env` di LibreFolio.

1. Aggiungi la riga (senza distinzione tra maiuscole e minuscole):

    ```env
    LIBREFOLIO_LOGIN_LIMIT=off
    ```

2. Riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`.

    Non viene più contato nulla e non viene rifiutato nulla. Su un'istanza gestita vale anche per le password di un backup
    provate prima di un ripristino, altrimenti limitate a 10 sbagliate ogni 15 minuti. Ogni avvio registra un
    [avviso](../configuration_security/startup_checks.md#startup-checks), con `accounts.login_limit` in `check`:
    `LIBREFOLIO_LOGIN_LIMIT=off: failed sign-ins are not limited; turn it back on unless this is a test instance`.

    Lo stesso controllo, su richiesta, è nella scheda **Sicurezza** di **Impostazioni › Amministrazione**: un avviso,
    conteggiato nel numero sulla scheda, finché il limite non torna attivo («Sicurezza» in
    [Impostazioni globali](../settings/security_tab.md)).

3. Per riattivare il limite, rimuovi la variabile o impostala su `on`, poi riavvia: vale dal successivo avvio.
   Qualsiasi altro valore arresta il server all'avvio ([Account e registrazioni](sign_ups.md#accounts)).
