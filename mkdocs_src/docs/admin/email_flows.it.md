# 📬 Email: link e messaggi

I messaggi che LibreFolio invia una volta che l'email funziona, flusso per flusso:

- i **link** per gli inviti e le reimpostazioni della password;
- le **password dimenticate**;
- i **limiti** su quelle email;
- la **verifica** dei nuovi indirizzi;
- la **conferma** di un nuovo indirizzo richiesta dal Profilo;
- l'avviso di un **cambio di indirizzo**.

Prima deve funzionare l'email: le variabili SMTP, la scheda **Email** e l'email di prova sono in [Email](email.md).
Quando un messaggio non parte: [Email: quando non funziona](email_troubleshooting.md).

---

## 🌐 Email con un link {: #public-url }

Un link di invito o di reimpostazione della password inviato per email è costruito **solo** da `LIBREFOLIO_PUBLIC_URL`.
Mai dall'indirizzo usato dal browser, né da qualsiasi altra cosa in una richiesta.

```mermaid
flowchart TD
    REQ["Email con un link da inviare"] --> CHK{"LIBREFOLIO_PUBLIC_URL<br>impostato e valido?"}
    CHK -->|"no"| REF["Rifiutato:<br>EMAIL_LINKS_UNAVAILABLE"]
    CHK -->|"sì"| BUILD["Link = LIBREFOLIO_PUBLIC_URL<br>+ pagina + parte segreta"]
    BROWSER["Indirizzo del browser,<br>dati della richiesta"] -. "mai usati" .-> BUILD
    BUILD --> MAIL["Email inviata,<br>il link funziona una volta"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class REF no
    class MAIL ok
```

L'email nomina l'istanza, tramite l'host di `LIBREFOLIO_PUBLIC_URL`, e dice per quanto tempo il link è valido.

```text
https://librefolio.example.com/reset-password#token=…
```

!!! info "🛡️ Perché"

    Chiunque può inviare a LibreFolio una richiesta che nomina un altro indirizzo.
    Se il link fosse costruito dalla richiesta, un estraneo potrebbe far sì che LibreFolio invii a uno dei tuoi utenti un link reale
    a un sito suo, e intercettarne la parte segreta quando l'utente lo apre.

**Dove impostarlo: il file `.env` di LibreFolio.** L'indirizzo a cui i tuoi utenti aprono LibreFolio:

```bash
LIBREFOLIO_PUBLIC_URL=https://librefolio.example.com
```

| Regola | Valore |
| --- | --- |
| Schema | `http://` o `https://`, poi un nome host |
| Vietati | nome utente o password, `?` o `#`, spazi |

È la stessa variabile che la riga di comando mette davanti ai link che stampa: [Account e registrazioni](configuration_accounts.md#accounts).

**Il ramo «no»** del diagramma (variabile mancante, o un indirizzo che infrange queste regole), oltre al rifiuto `EMAIL_LINKS_UNAVAILABLE`:

- l'email di prova funziona comunque;
- **Richiedi verifica email** non può essere attivato ([Verifica email](#verification));
- i link che copi, ad esempio dalla [riga di comando](cli_tools.md), restano come sono.

**Per quanto tempo i link sono validi**, scritto nell'email:

| Link | Valido per |
| --- | --- |
| Nuovo invito | 7 giorni |
| Reimpostazione password | 30 minuti |
| Verifica | 24 ore |
| Configurazione dell'amministratore iniziale | 72 ore |

**La parte segreta** del link viene dopo `#`: i browser non la inviano mai al server, quindi resta fuori dai log del server e del proxy.

**Per verificarlo:**

- Con l'email **Pronta**, Impostazioni › Amministrazione › Email mostra un avviso quando `LIBREFOLIO_PUBLIC_URL` non è impostato o non può essere usato, e il log di avvio ha una riga ([Cosa dice il log](email_troubleshooting.md#logs)).
- Una volta che può essere usato, la scheda mostra l'indirizzo e verifica, dal tuo browser, che questa istanza risponda lì: [L'indirizzo nei link delle email](email.md#links-check).
- Da qualsiasi luogo, `/api/v1/system/instance` mostra `"links": true` quando sia l'email che l'indirizzo sono a posto.

---

## 📨 Link inviati da un amministratore {: #admin-links }

Un link di invito o di reimpostazione della password creato da un amministratore può essere inviato per email, invece di essere copiato a mano.

Condizione: email **Pronta** e un `LIBREFOLIO_PUBLIC_URL` utilizzabile ([Email con un link](#public-url)).
Allora le finestre di invito e di reimpostazione della password di [Utenti e inviti](users/share_link.md#send-by-email) mostrano **Invia per email** sotto il link.

```mermaid
---
config:
  sequence:
    actorMargin: 20
    width: 120
    messageMargin: 20
---
sequenceDiagram
    participant A as Amministratore
    participant F as Finestra
    participant L as LibreFolio
    A->>F: Invita, o<br>link di reimpostazione password
    F-->>A: Link + Invia per email
    A->>F: Invia per email
    F->>L: Solo la parte segreta
    Note over L: Email: link da<br>LIBREFOLIO_PUBLIC_URL
    L-->>F: Esito
    F-->>A: Esito
```

**L'esito**, mostrato nella finestra:

```mermaid
flowchart TD
    S["Invia per email"] --> V{"Link valido?"}
    V -->|"scaduto, usato<br>o revocato"| NO["Rifiutato:<br>creane uno nuovo"]
    V -->|"sì"| P{"Email partita?"}
    P -->|"no"| ERR["Il motivo<br>(Errori di invio)"]
    P -->|"sì"| OK["Inviata a …<br>indirizzo e lingua"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class NO,ERR no
    class OK ok
```

| | Invito | Link di reimpostazione password |
| --- | --- | --- |
| **Invia a** | Inizia con l'indirizzo scritto nell'invito; puoi cambiarlo. | Nessun campo: va all'indirizzo del suo account. |
| **Lingua dell'email** | Scelta nella finestra (tabella sotto); senza scelta, la **Lingua predefinita** dell'istanza. | La lingua del suo account. |
| Contenuto | Ti nomina come la persona che invita e dice, quando è il caso, che il nuovo account sarà un amministratore. | — |
| Condizione | — | Solo finché l'account è attivo. |

| Scelta della lingua | Effetto |
| --- | --- |
| **La lingua dell'istanza** | L'email è nella **Lingua predefinita** dell'istanza ([Impostazioni globali](settings.md)). |
| English, Italiano, Français, Español | Per qualcuno che ne legge un'altra. |

La lingua dell'email riguarda solo l'email: non diventa la lingua dell'account che l'invito crea.

Per impostare la **Lingua predefinita** prima che un amministratore l'abbia salvata, **nel file `.env`** (`en`, `it`, `fr` o `es`):

```bash
LIBREFOLIO_DEFAULT_LANGUAGE=it
```

Vedi [Variabili d'ambiente](configuration_accounts.md#accounts).

- **Il link nell'email inizia con `LIBREFOLIO_PUBLIC_URL`**, qualunque **Indirizzo del server** mostri la finestra: solo la parte segreta del link viene inviata dalla finestra. La finestra lo dice sopra il pulsante.
- Perché un'email non è partita: [Errori di invio](email_troubleshooting.md#sending-errors).
- Ogni email conta ai fini del limite orario.

---

## 🗝️ Password dimenticate {: #forgot-password }

Chi ha dimenticato la password può chiedere un link di reimpostazione via email, con il proprio nome utente o indirizzo email, senza accedere.

**Prima della risposta:**

```mermaid
---
config:
  layout: elk
---
flowchart TD
    REQ["Password dimenticata?<br>nome utente o indirizzo email"] --> READY{"Email pronta e<br>LIBREFOLIO_PUBLIC_URL utilizzabile?"}
    READY -->|"no"| NOPE["Rifiutato: messaggio breve,<br>lo stesso per tutti"]
    READY -->|"sì"| ADDR{"Contatore per<br>indirizzo pieno?"}
    ADDR -->|"no"| NAME{"3 all'ora per questo<br>nome o indirizzo?"}
    NAME -->|"no"| INST{"Limite orario<br>dell'istanza esaurito?"}
    ADDR -->|"sì"| WAIT["Rifiutato: la risposta<br>dice quanto attendere"]
    NAME -->|"superato"| WAIT
    INST -->|"sì"| WAIT
    INST -->|"no"| RESP["La stessa risposta<br>per tutti"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    class NOPE,WAIT no
```

**Dopo la risposta, in silenzio:**

```mermaid
---
config:
  layout: elk
---
flowchart TD
    RESP["Risposta già data"] --> FIND{"Un account attivo<br>corrisponde?"}
    FIND -->|"no"| STOP1["Nulla"]
    FIND -->|"sì"| ADMIN{"Un link dell'amministratore<br>è ancora valido?"}
    ADMIN -->|"sì"| STOP1
    ADMIN -->|"no"| ACC{"Per account: 1 ogni 5 minuti<br>e 3 all'ora superati?"}
    ACC -->|"sì"| STOP2["Nulla"]
    ACC -->|"no"| BOX{"Per casella:<br>3 all'ora superate?"}
    BOX -->|"sì"| STOP2
    BOX -->|"no"| SEND["Email con il link:<br>30 minuti, una volta"]
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class SEND ok
```

L'email con il link è nella lingua dell'account.

**La stessa risposta per tutti**, che un account corrisponda o no:

> Se un account attivo corrisponde, il suo proprietario riceve un'email con un link per scegliere una nuova password

La ricerca dell'account e l'invio avvengono dopo la risposta: nessuno può usarla per scoprire quali account esistono.

- **L'account** viene trovato come lo trova l'accesso: nome utente o indirizzo email. L'email va al suo indirizzo.
- **Il link** sostituisce i link di reimpostazione che le richieste precedenti hanno inviato all'account. Un link creato da un amministratore, invece, non viene mai annullato da una richiesta.

È sicuro perché cambiare l'indirizzo email di un account richiede la password attuale ([Profilo](../user/settings/profile.md)): vedi [Note di sicurezza](email_troubleshooting.md#security).

**La pagina di accesso:**

| Stato dell'istanza | Cosa mostra la pagina |
| --- | --- |
| Email **Pronta** e un `LIBREFOLIO_PUBLIC_URL` utilizzabile | **Password dimenticata?** apre il modulo per farlo, senza i comandi del server (restano in [Strumenti a riga di comando](users/command_line.md#reset-a-password-or-lock-an-account)). Dopo una richiesta il modulo dice *Email inviata: controlla anche la cartella spam.*, lo stesso per tutti, e il suo pulsante fa il conto alla rovescia di 5 minuti, l'intervallo per un account, prima della richiesta successiva; ricaricare la pagina mantiene il conto alla rovescia. Su un'istanza gestita, sotto il modulo compare anche il consiglio dell'ultima riga. |
| Altrimenti, sulla tua installazione | Quel comando, aperto, sotto l'avviso: *Il recupero via email non è disponibile su questa istanza. Reimposta la password dal terminale del server, o chiedi al tuo amministratore un link di reimpostazione della password.* |
| Altrimenti, su un'istanza gestita, o quando la pagina non riesce a leggere la configurazione dell'istanza dal server | Solo il consiglio: *Chiedi al tuo amministratore un link di reimpostazione della password: può crearne uno per il tuo account.* |

Un amministratore crea quel link in **Impostazioni › Amministrazione › Utenti**, anche senza email ([Link di reimpostazione password](users/reset_links.md#reset-links)).

**I limiti:**

| Limite | Superato |
| --- | --- |
| `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` richieste all'ora (20 per impostazione predefinita) dallo stesso indirizzo. Un conteggio condiviso con le registrazioni e con **Invia di nuovo il link** ([Limiti sulle email di attivazione e reimpostazione password](#activation-limits)). Un indirizzo IPv6 conta per il suo /64, il blocco che un abbonato di solito detiene. | Rifiutate finché non si libera un posto in quel conteggio, o nel limite orario dell'istanza se quello attende più a lungo. La risposta dice quanto tempo. |
| 3 richieste all'ora per lo stesso nome utente o indirizzo email, che un account corrisponda o no | Rifiutate finché la più vecchia di esse non ha un'ora. |
| Il limite orario dell'istanza, `LIBREFOLIO_SMTP_MAX_PER_HOUR` | Rifiutata finché un'email non rientra di nuovo. |
| 3 email all'ora alla stessa casella, qualunque account riguardino e comunque sia scritto il suo indirizzo | Nulla viene inviato; la risposta resta la stessa. |
| 1 email ogni 5 minuti, e 3 all'ora, per lo stesso account, compresi i link creati da un amministratore | Nulla viene inviato; la risposta resta la stessa. Due richieste nello stesso momento non possono essere entrambe inviate. |

Dove risiedono i conteggi:

- il limite per account conta i link di reimpostazione dell'account nel database;
- gli altri sono tenuti nella memoria di ciascun processo del server: con più processi, ognuno ha il proprio conteggio, e un riavvio li dimentica;
- un'email di reimpostazione che non è partita conta comunque, per l'account e per la casella.

**Una casella, comunque sia scritto il suo indirizzo.** Il limite per casella conta gli alias di un indirizzo come una sola casella:

| Grafia | Casella conteggiata |
| --- | --- |
| Maiuscole | Non contano. |
| `name+news@example.com` | `name@example.com`: un `+tag` non conta, su qualsiasi dominio. |
| `first.last@googlemail.com` | `firstlast@gmail.com`: i punti di un indirizzo Gmail non contano, e `googlemail.com` è `gmail.com`. |

- I limiti delle [email di verifica](#verification-limits) e degli [avvisi di cambio email](#email-change-notice) contano allo stesso modo.
- Ogni email viene comunque inviata all'indirizzo esattamente come è registrato nell'account.
- Una casella che accetta posta sotto qualsiasi nome, come un dominio catch-all o `anything@user.fastmail.com` di Fastmail, conta ogni nome separatamente: solo il limite orario dell'istanza li trattiene.

**Dietro un reverse proxy**, l'indirizzo che conta è quello del visitatore, come lo legge LibreFolio ([L'indirizzo del visitatore](connection_proxy.md#client-address)):

```mermaid
---
config:
  layout: elk
---
flowchart TD
    Q1{"LIBREFOLIO_CLIENT_IP_HEADER<br>impostato?"} -->|"sì"| HDR["Indirizzo nell'header del proxy<br>(Fly-Client-IP, X-Real-IP)"]
    Q1 -->|"no"| Q2{"Proxy elencato in<br>FORWARDED_ALLOW_IPS?"}
    Q2 -->|"sì"| XFF["uvicorn legge<br>X-Forwarded-For"]
    Q2 -->|"no: proxy non fidato"| Q3{"Indirizzo<br>del proxy"}
    Q3 -->|"locale: Docker, LAN, VPN"| LOC["Limiti per indirizzo saltati;<br>gli altri contano"]
    Q3 -->|"pubblico: un CDN"| PUB["Tutti condividono<br>il conteggio del proxy"]
```

- **Con `LIBREFOLIO_CLIENT_IP_HEADER`**, **nel file `.env`**, LibreFolio legge l'indirizzo nell'header che il tuo proxy imposta con l'indirizzo del visitatore (`Fly-Client-IP` su Fly.io, `X-Real-IP` da Nginx):

    ```bash
    LIBREFOLIO_CLIENT_IP_HEADER=X-Real-IP
    ```

    Impostalo solo se ogni richiesta attraversa quel proxy: un visitatore che raggiunge LibreFolio direttamente potrebbe scrivere l'header.

- **Altrimenti** è l'indirizzo che vede il server (uvicorn). uvicorn prende l'indirizzo del visitatore dall'header `X-Forwarded-For` del proxy solo quando l'indirizzo del proxy è elencato in `FORWARDED_ALLOW_IPS` (`127.0.0.1` quando non impostato). Elenca lì gli indirizzi o le reti del tuo proxy, **nel file `.env`**:

    ```bash
    FORWARDED_ALLOW_IPS=172.18.0.0/16
    ```

    Mai `*`: uvicorn prenderebbe il primo indirizzo dell'header, che il visitatore può scrivere.

- **Un proxy non fidato su un indirizzo locale**, come un container proxy davanti all'immagine Docker, la configurazione abituale: un visitatore non può esaurire per tutti il conteggio di **Password dimenticata?**, di **Invia di nuovo il link** e delle registrazioni. I limiti per nome utente o indirizzo email, per account e per casella, e il limite orario dell'istanza, contano comunque. Il log avverte una volta per processo del server, e i controlli di sicurezza lo segnalano come un avviso di `platform.client_address` ([L'indirizzo del visitatore](connection_proxy.md#client-address)).
- **Un proxy non fidato su un indirizzo pubblico**, come un CDN: le prime `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` richieste di chiunque esauriscono il conteggio attraverso il proxy per tutti, fino a un'ora. Segnala il proxy a LibreFolio.

---

## 🚦 Limiti sulle email di attivazione e reimpostazione password {: #activation-limits }

Le email che attivano un account e quelle che reimpostano una password sono trattenute da **due contatori**, gli stessi per ogni modo di richiederle.
Ognuno conta sugli ultimi 60 minuti, nella memoria di ciascun processo del server.

| Contatore | Variabile | Predefinito | Cosa conta |
| --- | --- | --- | --- |
| **Per indirizzo** | `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` | 20 all'ora | Le email che partono per un indirizzo client (un indirizzo IPv6 per il suo /64), in un unico conteggio: le registrazioni, ogni **Invia di nuovo il link** con la password corretta e ogni **Password dimenticata?** per un account che esiste. I tentativi non contano (diagramma sotto). |
| **Per istanza** | `LIBREFOLIO_SMTP_MAX_PER_HOUR` | 50 all'ora | Ogni email che l'istanza invia: attivazioni, reimpostazioni, inviti, avvisi. |

**Il contatore per indirizzo conta le email che partono, non i tentativi:**

```mermaid
flowchart TD
    REQ["Registrazione, Invia di nuovo il link,<br>Password dimenticata?"] --> FULL{"Contatore per<br>indirizzo pieno?"}
    FULL -->|"sì, registrazione"| HELD["Account creato,<br>email trattenuta"]
    FULL -->|"sì, gli altri due"| REJ["Rifiutato subito,<br>prima della password"]
    FULL -->|"no"| NEXT["Gli altri controlli<br>(diagramma sotto)"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    class REJ no
```

**Quando il contatore non è pieno**, il posto viene consumato solo se gli altri controlli passano:

```mermaid
flowchart TD
    OTHER{"Gli altri controlli: password,<br>nome esistente, account, casella, istanza"} -->|"rifiutato"| FREE["Nessun posto consumato"]
    OTHER -->|"superato"| SEND["Consuma un posto, ora"]
    SEND --> SMTP{"Il server SMTP<br>lo accetta?"}
    SMTP -->|"no"| CNT["Resta conteggiata:<br>è stata tentata"]
    SMTP -->|"sì"| OK["Inviata"]
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class OK ok
```

Non costano nulla al contatore:

- una password errata: ha il proprio limite;
- una richiesta per un nome che nessun account ha (per **Password dimenticata?**, la risposta è la stessa che un account corrisponda o no);
- una richiesta rifiutata da un altro limite, come un **Invia di nuovo il link** rifiutato dal limite per account o per casella.

Altri tre limiti restano come sono. Non sono contatori di email di attivazione, e raramente contano per un account la cui email è stata trattenuta: nulla ha ancora raggiunto la sua casella.

| Limite | Si applica a |
| --- | --- |
| Il limite dell'accesso sulle **password errate** ([Accessi falliti](configuration_accounts.md#login-limit)) | **Invia di nuovo il link**, che lo condivide con la pagina di accesso. |
| **3 email all'ora alla stessa casella** | LibreFolio non può essere usato per inondare l'indirizzo di qualcun altro. |
| **1 email ogni 5 minuti, e 3 all'ora, per lo stesso account** | **Invia di nuovo il link**. |

**Quanto attendere.** La risposta dice quanti secondi attendere, e quel tempo è esatto: il **più lungo** delle attese dei contatori che hanno trattenuto la richiesta.
La stessa richiesta fatta in quel momento passa, a meno che altri dalla stessa rete non abbiano usato il posto nel frattempo: la risposta allora dice il nuovo tempo.

**Un esempio.** Un ufficio con un indirizzo internet e un limite di 20.

| Ora | Cosa succede |
| --- | --- |
| 9:00 – 9:40 | Venti colleghi si registrano: le loro venti email partono. |
| 9:45 | Il ventunesimo, Mario, si registra. Il suo account è creato, ma la sua email è trattenuta: la pagina gli dice di riprovare tra circa 15 minuti, il tempo finché l'email delle 9:00 non esce dal conteggio alle 10:00. |
| 9:46 | Mario accede e chiede di nuovo il link: lo stesso contatore lo rifiuta, per 14 minuti. |
| 10:00 | Chiede di nuovo con nome utente e password: il link parte. |

Il contatore per indirizzo è condiviso di proposito, con una conseguenza da sapere: quando una rete ha esaurito il suo conteggio con le registrazioni, anche **Password dimenticata?** da quella rete attende, finché un posto non si libera.

Per una rete in cui molte persone si registrano insieme, come una scuola o un ufficio, alza `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` **nel file `.env`**.
Riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`.

---

## ✅ Verifica email {: #verification }

Con **Richiedi verifica email** attivo, un nuovo account non può accedere finché il suo proprietario non conferma l'indirizzo con un link che LibreFolio invia per email all'account.

**Dove:** l'interruttore è in **Impostazioni › Amministrazione › Impostazioni globali**, categoria **Sicurezza** ([Impostazioni globali](settings.md)). È disattivato per impostazione predefinita.

**La registrazione:**

```mermaid
flowchart TD
    REG["Registrazione,<br>anche con un invito"] --> SW{"Richiedi verifica email<br>attiva?"}
    SW -->|"no"| ACTIVE["Account attivo"]
    SW -->|"sì"| CAN{"Un'email con un link<br>può partire?"}
    CAN -->|"no"| NOREG["Nessun account creato:<br>La registrazione non è possibile al momento…"]
    CAN -->|"sì"| CREATE["Account creato,<br>in attesa"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class NOREG no
    class ACTIVE ok
```

**Poi l'email di verifica:**

```mermaid
---
config:
  layout: elk
---
flowchart TD
    CREATE["Account creato, in attesa"] --> LIM{"Contatore per indirizzo o<br>limite orario dell'istanza pieno?"}
    LIM -->|"sì"| HELD["Pagina: riprova tra<br>circa N minuti"]
    LIM -->|"no"| TEXT["Pagina: account creato.<br>Ti stiamo inviando…"]
    TEXT --> BOX{"Dopo la risposta:<br>casella 3 all'ora, errore SMTP,<br>email non funzionante?"}
    BOX -->|"trattenuta"| LOG["Solo nel log:<br>non inviata"]
    BOX -->|"riavvio"| NOLINE["Nessuna email,<br>nessuna riga"]
    BOX -->|"parte"| MAIL["Email con il link:<br>24 ore, una volta"]
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class MAIL ok
```

**Infine il clic sul link:**

```mermaid
flowchart TD
    MAIL["Link nell'email"] --> OPEN["Pagina con il pulsante<br>Conferma il mio indirizzo email"]
    OPEN -->|"solo aperto, nessun clic"| NOTHING["Nulla:<br>il link resta valido"]
    OPEN -->|"clic"| DONE["Account attivo: pagina<br>di accesso, con una conferma"]
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class DONE ok
```

**Chi attende:** ogni account creato dalla pagina di registrazione mentre l'interruttore è attivo, compresi quelli aperti con un invito.

Non attendono mai:

- il primo account di una nuova istanza, il suo amministratore;
- l'amministratore che LibreFolio crea da `LIBREFOLIO_ADMIN_EMAIL`, attivato dal suo link di configurazione;
- gli account creati con `user create` sulla [riga di comando](cli_tools.md);
- gli account che già esistono.

**I testi della pagina di accesso** subito dopo la registrazione:

| Caso | Testo |
| --- | --- |
| L'email può partire | *Account creato. Ti stiamo inviando un'email con un link per attivarlo: aprila entro 24 ore, poi accedi. Nessuna email dopo qualche minuto? Controlla la cartella spam, poi accedi con il tuo nome utente e la tua password: ti verrà offerto un nuovo link.* |
| L'indirizzo client ha già ricevuto le email di `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` registrazioni (20 per impostazione predefinita) nell'ultima ora, o il limite orario dell'istanza è esaurito | *Account creato. Email di attivazione bloccata per troppi tentativi: riprova tra circa N minuti inserendo utente e password nella pagina di accesso, per ottenere un nuovo invio.* |

- N è esatto: il tempo finché entrambi i contatori ammettono una nuova email ([Limiti sulle email di attivazione e reimpostazione password](#activation-limits)).
- Dietro un reverse proxy di cui LibreFolio non si fida, su un indirizzo locale (la configurazione Docker abituale), nulla viene conteggiato per indirizzo, quindi il secondo testo non compare mai ([Password dimenticate](#forgot-password)).
- *Ti stiamo inviando un'email* significa che l'email è in coda, non che sia stata consegnata: parte dopo la risposta, e può comunque non partire ([Limiti delle email di verifica](#verification-limits)).

**L'email**, *Conferma il tuo indirizzo email*, è nella **Lingua predefinita** dell'istanza: un nuovo account non ha ancora una lingua propria.
Il suo link inizia con `LIBREFOLIO_PUBLIC_URL` ([Email con un link](#public-url)).

!!! info "🔍 Perché serve un clic"

    I filtri mail che scansionano i link, come Microsoft Defender Safe Links, aprono i link di un messaggio in un
    browser che esegue script: se bastasse aprire, il filtro attiverebbe l'account al posto del suo proprietario.
    Una tale apertura non spende nulla; il link resta valido per il suo proprietario.
    Chi apre un link senza essersi registrato deve solo chiudere la pagina.

**Finché l'indirizzo non è confermato**, l'account non può accedere, ma può chiedere un nuovo link:

```mermaid
flowchart TD
    LOGIN["Accesso con nome utente<br>e password"] --> PW{"Password?"}
    PW -->|"errata"| REF["Il solito rifiuto dell'accesso:<br>nessuno scopre di più"]
    PW -->|"corretta"| MSG["Indirizzo non ancora verificato:<br>viene offerto Invia di nuovo il link"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    class REF no
```

**Invia di nuovo il link**, i primi controlli:

```mermaid
---
config:
  layout: elk
---
flowchart TD
    RS["Invia di nuovo il link:<br>nome utente e password"] --> L1{"Contatore per<br>indirizzo pieno?"}
    L1 -->|"sì"| W["Rifiutato: la pagina dice<br>tra quanti minuti riprovare"]
    L1 -->|"no"| L2{"Limite password errate<br>raggiunto?"}
    L2 -->|"sì"| W
    L2 -->|"no"| PW2{"Password corretta?"}
    PW2 -->|"no"| REF["Il solito<br>rifiuto dell'accesso"]
    PW2 -->|"sì"| GO["Controlli sull'account<br>(diagramma sotto)"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    class W,REF no
```

**Con la password corretta**, i controlli sull'account:

```mermaid
---
config:
  layout: elk
---
flowchart TD
    GO["Password corretta"] --> L3{"Per account: 1 ogni 5 minuti<br>e 3 all'ora superati?"}
    L3 -->|"no"| L4{"Casella: 3 all'ora<br>superate?"}
    L4 -->|"no"| L5{"Limite orario<br>dell'istanza esaurito?"}
    L3 -->|"sì"| W["Rifiutato: la pagina dice<br>tra quanti minuti riprovare"]
    L4 -->|"sì"| W
    L5 -->|"sì"| W
    L5 -->|"no"| L6{"Link scaduto e<br>nessun posto libero?"}
    L6 -->|"sì"| ASK["Al proprietario viene detto<br>di chiedere a te"]
    L6 -->|"no"| NEW["Nuovo link: quelli precedenti<br>smettono di funzionare"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class W,ASK no
    class NEW ok
```

Cosa vede la persona, passo per passo: *Se LibreFolio ti chiede di confermare la tua email* in [Per iniziare](../user/getting-started.md).

### 🔀 Attivarlo e disattivarlo {: #verification-switch }

```mermaid
---
config:
  layout: elk
---
flowchart TD
    OFF["Disattivato"] -->|"attiva: solo se un'email<br>con un link può partire"| ON["Attivato"]
    ON -->|"disattiva: funziona sempre"| OFF
    ON -->|"l'email smette di funzionare"| BROKEN["Attivato, nessuna email parte:<br>nessuno può registrarsi"]
    BROKEN -->|"sistema l'email"| ON
    BROKEN -->|"disattiva"| OFF
```

«Un'email con un link può partire» = email **Pronta** ([Impostazioni › Amministrazione › Email](email.md#email-tab)) e un `LIBREFOLIO_PUBLIC_URL` utilizzabile ([Email con un link](#public-url)).

| Passo | Cosa dice LibreFolio |
| --- | --- |
| Attivare, ma nessuna email con un link può partire | L'interruttore è in grigio, con il suggerimento: *Richiede che un'email con un link possa partire: configura prima SMTP e LIBREFOLIO_PUBLIC_URL (Impostazioni › Amministrazione › Email).* |
| Se la situazione cambia tra l'apertura della scheda e il salvataggio | Il salvataggio viene rifiutato e nulla di esso viene memorizzato: *La verifica email richiede che un'email con un link possa partire, e nessuna può partire ora: controlla Impostazioni › Amministrazione › Email.* |
| Attivo: salvare le altre impostazioni | Funziona sempre, anche se nel frattempo l'email ha smesso di funzionare. |
| Disattivare | Gli account già in attesa continuano ad attendere: i loro link funzionano ancora, e così **Invia di nuovo il link**. Per farne entrare uno subito, attivalo ([Account in attesa](#verification-waiting)). |
| L'email smette di funzionare mentre è attivo (il server o una variabile si guasta) | Nessuno può più registrarsi, nemmeno con un invito, che resta valido; nessun account viene creato. La pagina di registrazione dice: *La registrazione non è possibile al momento: questa istanza non può inviare l'email di verifica. Riprova più tardi, o chiedi al suo amministratore.* Solo il primo account di una nuova istanza viene lasciato passare. **Invia di nuovo il link** fallisce allo stesso modo. Sistema l'email ([Quando non funziona](email_troubleshooting.md#troubleshooting)) o disattiva l'interruttore. |

### ⏳ Account in attesa {: #verification-waiting }

**Verso Attivo:**

```mermaid
flowchart TD
    W["In attesa, link valido<br>(posto occupato)"] -->|"clic su Conferma"| A["Attivo"]
    W -->|"Riattiva, o user activate"| A
    W -->|"24 ore: il link scade"| E["In attesa, link scaduto<br>(posto libero)"]
    E -->|"Invia di nuovo il link"| W
    E -->|"Riattiva, o user activate"| A
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class A ok
```

**Per respingerlo:**

```mermaid
flowchart TD
    W["In attesa, link valido<br>(posto occupato)"] -->|"Elimina"| D["Eliminato"]
    E["In attesa, link scaduto<br>(posto libero)"] -->|"Elimina"| D
    W -->|"user deactivate, o<br>PATCH is_active false"| X["Disattivato:<br>link disattivati, posto libero"]
    E -->|"user deactivate, o<br>PATCH is_active false"| X
```

**Dove:** in **Impostazioni › Amministrazione › Utenti**, un account in attesa mostra il badge **In attesa di verifica**, non **Disattivato**, anche una volta scaduto il suo link.
Passa il mouse sul badge, o apri la riga, per il suggerimento: il proprietario non ha ancora aperto il link, l'accesso ne offre uno nuovo, e **Riattiva** fa entrare l'account subito.

| Passo | Fatti che il diagramma non dice |
| --- | --- |
| Il posto del limite utenti (`LIBREFOLIO_MAX_USERS`) | Occupato come se ci fosse un invito aperto. Il posto è di nuovo libero quando l'ultimo link inviato scade, 24 ore dopo; su un'istanza piena, **Invia di nuovo il link** dice al proprietario di chiedere a te. |
| **Riattiva** ([Account in attesa della loro email](users/waiting.md#waiting)), o `user activate` sulla [riga di comando](cli_tools.md) | Fa entrare l'account senza l'email: può accedere subito, e i link già inviati smettono di funzionare. Mentre il link è valido il posto è già conteggiato, quindi **Riattiva** funziona anche su un'istanza piena e `user activate` non stampa alcun avviso di limite. Una volta scaduto il link, serve un posto libero, come per qualsiasi account disattivato. |
| **Elimina** ([Eliminare un account](users/delete.md#delete)) | Per respingerlo. La scheda Utenti stessa non offre **Disattiva** per un account che non è attivo: lì, **Elimina** è la via. |
| `user deactivate` sulla riga di comando, o l'API amministratore con `is_active: false` | Per respingerlo. Disattivato, smette di attendere: i suoi link smettono di funzionare, il suo posto è libero, la sua riga mostra **Disattivato** da quel momento in poi, e l'accesso dice al proprietario che l'account è disabilitato. |

L'endpoint dell'API amministratore:

```text
PATCH /api/v1/users/{id}
```

### 📏 Limiti delle email di verifica {: #verification-limits }

I controlli di **Invia di nuovo il link** sono nel diagramma di [Verifica email](#verification); qui i numeri, e cosa vede chi li supera.

| Limite | Superato |
| --- | --- |
| `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` email all'ora (20 per impostazione predefinita) dallo stesso indirizzo, contando le email che partono: le registrazioni, **Invia di nuovo il link** con la password corretta e **Password dimenticata?** per un account che esiste. Un indirizzo IPv6 conta per il suo /64. | I successivi nuovi account vengono comunque creati e attendono, ma le loro email non partono: la pagina di accesso lo dice subito dopo la registrazione, con quanto tempo attendere; i proprietari chiedono di nuovo il link dalla pagina di accesso una volta trascorso quel tempo. **Invia di nuovo il link** è rifiutato per lo stesso tempo. |
| Il limite dell'accesso sulle password errate, condiviso con la pagina di accesso: 10 ogni 15 minuti per lo stesso nome utente o indirizzo email, 50 dallo stesso indirizzo ([Accessi falliti](configuration_accounts.md#login-limit)) | Rifiutato prima che la password sia controllata: la pagina dice in quanti minuti riprovare. La password corretta cancella i fallimenti di ciò che è stato digitato. |
| 1 email ogni 5 minuti, e 3 all'ora, per lo stesso account, compresa l'email della registrazione | Rifiutato: la pagina dice in quanti minuti riprovare. |
| 3 email all'ora alla stessa casella, qualunque account riguardino e comunque sia scritto il suo indirizzo ([Password dimenticate](#forgot-password)): l'email di una registrazione e i link inviati di nuovo allo stesso modo, e solo le email che sono partite | **Invia di nuovo il link** è rifiutato: la pagina dice in quanti minuti riprovare. Dopo una registrazione, l'account è creato e attende, ma nessuna email parte, e nulla lo dice al proprietario: la pagina mostra il suo testo abituale, che già dice cosa fare (controlla la cartella spam, poi accedi per ottenere un nuovo link). |
| Il limite orario dell'istanza, `LIBREFOLIO_SMTP_MAX_PER_HOUR` | Rifiutato finché un'email non rientra di nuovo. Una registrazione fatta mentre è esaurito è trattenuta come una oltre il limite del suo indirizzo. |
| Un posto libero, una volta scaduto il link dell'account | Rifiutato: al proprietario viene detto di chiedere a te. |

**Cosa resta invisibile** dopo una registrazione. Nessuno di questi raggiunge la pagina:

- il limite della casella di 3 email di verifica all'ora;
- il limite orario dell'istanza, quando è esaurito solo dopo la risposta (esaurito prima, la pagina lo dice: l'email è trattenuta);
- un errore SMTP;
- email o `LIBREFOLIO_PUBLIC_URL` che hanno smesso di funzionare nel frattempo;
- un riavvio.

Solo il log lo dice ([Cosa dice il log](email_troubleshooting.md#logs)):

```text
Verification email: not sent
Verification email: the request failed
```

Un riavvio prima che l'email parta non lascia alcuna riga.
L'account resta in attesa con la sua email trattenuta, e **Invia di nuovo il link** lo recupera: è per questo che il testo della pagina dice alla persona cosa fare quando non arriva nulla.

!!! info "🔍 Perché il limite della casella non viene controllato prima della risposta"

    È deliberato. Una registrazione che rispondesse diversamente quando la casella ha appena ricevuto email
    direbbe a chiunque si registri con l'indirizzo di qualcun altro se quella casella le sta ricevendo.

Inoltre:

- un link la cui email non è partita non conta né per l'account né per la casella;
- se l'account smette di attendere nel frattempo (indirizzo confermato, o un amministratore lo ha attivato o disattivato), nessun nuovo link viene inviato;
- i limiti per indirizzo e per casella sono tenuti nella memoria di ciascun processo del server (ognuno ha il proprio conteggio; un riavvio li dimentica), e dietro un reverse proxy l'indirizzo che conta segue le regole di [Password dimenticate](#forgot-password).

---

## 📬 Cambi di email verificati {: #email-change-verified }

Con l'email funzionante **e** un `LIBREFOLIO_PUBLIC_URL` utilizzabile ([Email con un link](#public-url)) — la stessa condizione che **Email** mostra come «link pronti» — un nuovo indirizzo digitato in [Profilo](../user/settings/profile.md#email-change-verified) non cambia l'account. Il cambio attende un link inviato al nuovo indirizzo, e l'account mantiene il suo indirizzo e le sue sessioni finché non si fa clic sul link.

```mermaid
flowchart TD
    A["Nuovo indirizzo salvato nel Profilo,<br>con la password attuale"] --> B{"Email e LIBREFOLIO_PUBLIC_URL<br>entrambi utilizzabili?"}
    B -->|"no"| C["L'indirizzo cambia subito<br>(Cambi di indirizzo email, sotto)"]
    B -->|"sì"| D["Link di 24 ore al NUOVO indirizzo,<br>avviso a quello vecchio"]
    D --> E{"Il link si apre: la pagina lo controlla,<br>prima di qualsiasi clic e senza spenderlo"}
    E -->|"non più valido"| X["Dice subito perché,<br>nessun pulsante Conferma"]
    E -->|"nessun accesso"| F["Chiede di accedere<br>con l'account che l'ha richiesto"]
    E -->|"un altro account ha effettuato l'accesso"| H["Dice che il link non è di quell'account;<br>il suo pulsante lo disconnette, poi l'accesso"]
    F -->|"accesso effettuato, di nuovo sulla pagina"| E
    H -->|"accesso effettuato, di nuovo sulla pagina"| E
    E -->|"accesso effettuato a quell'account"| R["Il pulsante Conferma"]
    R -->|"clic"| G["L'indirizzo cambia, verificato;<br>questo browser resta connesso,<br>le altre sessioni terminano"]
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class G ok
```

| | Il cambio che attende |
| --- | --- |
| **Le due email** | Una **conferma** con il link al nuovo indirizzo, e un **avviso** «è stato richiesto un cambio» all'indirizzo che l'account ha ora, inviato dopo la risposta. Entrambe si aprono con un semplice «Salve,» e non dicono nulla dell'altro indirizzo; l'avviso non ha link. La conferma scrive anche il link per esteso sotto il suo pulsante, per i programmi di posta che rimuovono i link dai pulsanti. |
| **Il link** | 24 ore, una volta. Viene sostituito, mai accumulato: una nuova richiesta, un «Invia di nuovo» o un annullamento lascia valido solo il più recente; un cambio o una reimpostazione della password, una disattivazione o una revoca da parte di un amministratore ([Link dell'account](users/account_links.md#account-links)) lo terminano. |
| **Chi può confermare** | Solo l'account che l'ha chiesto, con accesso effettuato. Appena il link si apre, la pagina lo controlla senza spenderlo: senza quella sessione chiede di accedere; con quella di un altro account dice che il link non è di quell'account, mai di chi sia; un link non più valido dice perché a chiunque. Solo il clic su **Conferma** cambia qualcosa, quindi un programma di posta che apre i link da solo non conferma nulla. |
| **Un indirizzo occupato** | Non riservato mentre attende. Se un altro account lo prende prima, il link smette di funzionare, e un «Invia di nuovo» è rifiutato. La pagina lo comunica al clic su **Conferma**: il controllo all'apertura non guarda l'indirizzo. |
| **Limiti** | Per account: 5 email di conferma all'ora, e «Invia di nuovo» non prima di 60 secondi dall'ultima. Per la nuova casella: 3 all'ora, comunque sia scritto l'indirizzo ([Password dimenticate](#forgot-password)). Per la vecchia casella: 3 avvisi «è stato richiesto un cambio» all'ora, a parte gli avvisi di un cambio completato. E il [limite orario](email.md) dell'istanza. Superato un limite la richiesta è rifiutata (`429`, con l'attesa) e nulla viene scritto. |
| **Quando l'email non parte** | Il rifiuto o il silenzio del server termina la richiesta: il link è revocato e nulla attende (`502`); un limite esaurito è un `429`. **Mai** un fallback al cambio immediato: salterebbe il controllo. Le email che non sono partite non contano per alcun limite. |
| **Il proprietario di un'istanza gestita** | Invariato: non può cambiare il proprio indirizzo dal Profilo, e il cambio effettuato dall'host viene confermato con un link che riceve al nuovo indirizzo, senza bisogno di sessione ([Cambi di indirizzo email](#email-change-notice)). |

L'amministratore vede l'account contrassegnato **Cambio email in sospeso** nella scheda [Utenti](users/index.md), e può revocare il link. Le email di un cambio **completato** vengono inviate quando il clic conferma: vedi sotto.

---

## 🔔 Cambi di indirizzo email {: #email-change-notice }

Quando l'indirizzo email di un account è cambiato, in [Profilo](../user/settings/profile.md), LibreFolio scrive due brevi email, nella lingua dell'account: un **avviso** all'indirizzo che l'account aveva **prima**, e una **conferma** al **nuovo** indirizzo, che ora è quello dell'account. Quando il cambio ha atteso una [conferma](#email-change-verified), queste due partono una volta effettuato il clic.

```mermaid
---
config:
  layout: elk
---
flowchart TD
    CH["Cambio di indirizzo email<br>nel Profilo"] --> OK["Il cambio va a buon fine:<br>la risposta non attende mai l'email"]
    OK --> CASE{"Sono cambiate solo le maiuscole<br>delle lettere A-Z?"}
    CASE -->|"sì: non è un cambio"| SKIP["Nessun avviso"]
    CASE -->|"no"| LIM{"3 cambi all'ora<br>per l'account superati?"}
    LIM -->|"sì"| SKIP
    LIM -->|"no"| EN{"Email attiva?"}
    EN -->|"no"| LOG["Nulla: una riga informativa<br>nel log, non un avviso"]
    EN -->|"sì"| SEND["Avviso al vecchio indirizzo,<br>nella lingua dell'account"]
    SEND --> NEW["Conferma al nuovo indirizzo,<br>nella lingua dell'account"]
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class SEND,NEW ok
```

| | L'avviso e la conferma |
| --- | --- |
| **Destinatari** | L'avviso al vecchio indirizzo, poi la conferma al nuovo. Ognuna procede per conto proprio: se una non può partire, l'altra parte comunque, e nessuna delle due annulla il cambio. |
| **Cosa non dicono** | L'avviso non mostra nulla del nuovo indirizzo, nemmeno il dominio; la conferma nulla del vecchio. Nessuna delle due ha il nome utente: entrambe si aprono con un semplice «Salve,» ([Note di sicurezza](email_troubleshooting.md#security)). |
| **Cosa dice l'avviso** | Che l'indirizzo è cambiato. Se il proprietario non ha fatto il cambio, qualcuno potrebbe stare usando il suo account: deve cambiare la password subito se ancora può, e dirlo a te. Nessun link. |
| **Cosa dice la conferma** | Che questo indirizzo è ora quello dell'account: con esso si accede e lì arrivano le sue email. A chi non ha un account sull'istanza viene detto che qualcuno ha digitato l'indirizzo per errore, e di dirlo a te. Nessun link. |
| **Nome dell'istanza** | L'host di `LIBREFOLIO_PUBLIC_URL`, con la sua porta se ne ha una, o «LibreFolio» quando la variabile non è impostata o non può essere usata: senza link, l'avviso non ne ha bisogno. |
| **Limite orario** | Conta come qualsiasi email. |
| **3 all'ora per account e per casella** | 3 cambi con email all'ora per account, e 3 email all'ora per casella, comunque sia scritto il suo indirizzo ([Password dimenticate](#forgot-password)). Una casella oltre il suo limite non riceve nulla, l'altro indirizzo riceve comunque la sua email. Senza questi limiti, un account potrebbe puntare la sua email a qualsiasi indirizzo e cambiarlo di nuovo, per far sì che la tua istanza scriva a quell'indirizzo. |
| **Maiuscole** | `Anna@example.com` per `anna@example.com` non è un cambio di indirizzo: nessuna email parte. Le lettere accentate contano come diverse: `Émile@example.com` per `émile@example.com` è un cambio, con il suo avviso. |

---

## 🔗 Correlati

- 📄 **[Email](email.md)** — Dove risiede la configurazione, Le variabili, Esempi, …
- 📄 **[Email: quando non funziona](email_troubleshooting.md)** — Quando non funziona, Note di sicurezza
