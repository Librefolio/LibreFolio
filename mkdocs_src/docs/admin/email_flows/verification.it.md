# ✅ Verifica email {: #verification }

Con **Richiedi verifica email** attivo, un nuovo account non può accedere finché il suo proprietario non conferma l'indirizzo con un link che LibreFolio invia per email all'account.

**Dove:** l'interruttore è in **Impostazioni › Amministrazione › Impostazioni globali**, categoria **Sicurezza** ([Impostazioni globali](../settings/index.md)). È disattivato per impostazione predefinita.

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
- gli account creati con `user create` sulla [riga di comando](../cli_tools/index.md);
- gli account che già esistono.

**I testi della pagina di accesso** subito dopo la registrazione:

| Caso | Testo |
| --- | --- |
| L'email può partire | *Account creato. Ti stiamo inviando un'email con un link per attivarlo: aprila entro 24 ore, poi accedi. Nessuna email dopo qualche minuto? Controlla la cartella spam, poi accedi con il tuo nome utente e la tua password: ti verrà offerto un nuovo link.* |
| L'indirizzo client ha già ricevuto le email di `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` registrazioni (20 per impostazione predefinita) nell'ultima ora, o il limite orario dell'istanza è esaurito | *Account creato. Email di attivazione bloccata per troppi tentativi: riprova tra circa N minuti inserendo utente e password nella pagina di accesso, per ottenere un nuovo invio.* |

- N è esatto: il tempo finché entrambi i contatori ammettono una nuova email ([Limiti sulle email di attivazione e reimpostazione password](activation_limits.md#activation-limits)).
- Dietro un reverse proxy di cui LibreFolio non si fida, su un indirizzo locale (la configurazione Docker abituale), nulla viene conteggiato per indirizzo, quindi il secondo testo non compare mai ([Password dimenticate](forgot_password.md#forgot-password)).
- *Ti stiamo inviando un'email* significa che l'email è in coda, non che sia stata consegnata: parte dopo la risposta, e può comunque non partire ([Limiti delle email di verifica](verification_limits.md#verification-limits)).

**L'email**, *Conferma il tuo indirizzo email*, è nella **Lingua predefinita** dell'istanza: un nuovo account non ha ancora una lingua propria.
Il suo link inizia con `LIBREFOLIO_PUBLIC_URL` ([Email con un link](public_url.md#public-url)).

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

Cosa vede la persona, passo per passo: *Se LibreFolio ti chiede di confermare la tua email* in [Per iniziare](../../user/getting-started/index.md).

---

## 🔀 Attivarlo e disattivarlo {: #verification-switch }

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

«Un'email con un link può partire» = email **Pronta** ([Impostazioni › Amministrazione › Email](../email/email_tab.md#email-tab)) e un `LIBREFOLIO_PUBLIC_URL` utilizzabile ([Email con un link](public_url.md#public-url)).

| Passo | Cosa dice LibreFolio |
| --- | --- |
| Attivare, ma nessuna email con un link può partire | L'interruttore è in grigio, con il suggerimento: *Richiede che un'email con un link possa partire: configura prima SMTP e LIBREFOLIO_PUBLIC_URL (Impostazioni › Amministrazione › Email).* |
| Se la situazione cambia tra l'apertura della scheda e il salvataggio | Il salvataggio viene rifiutato e nulla di esso viene memorizzato: *La verifica email richiede che un'email con un link possa partire, e nessuna può partire ora: controlla Impostazioni › Amministrazione › Email.* |
| Attivo: salvare le altre impostazioni | Funziona sempre, anche se nel frattempo l'email ha smesso di funzionare. |
| Disattivare | Gli account già in attesa continuano ad attendere: i loro link funzionano ancora, e così **Invia di nuovo il link**. Per farne entrare uno subito, attivalo ([Account in attesa](verification_waiting.md#verification-waiting)). |
| L'email smette di funzionare mentre è attivo (il server o una variabile si guasta) | Nessuno può più registrarsi, nemmeno con un invito, che resta valido; nessun account viene creato. Altro sotto la tabella. |

Quando l'email smette di funzionare mentre l'interruttore è attivo:

- la pagina di registrazione dice: *La registrazione non è possibile al momento: questa istanza non può inviare l'email di verifica.
  Riprova più tardi, o chiedi al suo amministratore.* Solo il primo account di una nuova istanza viene lasciato passare;
- **Invia di nuovo il link** fallisce allo stesso modo;
- sistema l'email ([Quando non funziona](../email_troubleshooting/index.md#troubleshooting)) o disattiva l'interruttore.
