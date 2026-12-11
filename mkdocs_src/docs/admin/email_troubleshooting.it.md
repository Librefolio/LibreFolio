# 🛠️ Email: quando non funziona

Pagina di diagnosi: le email non partono.
Per ogni errore trovi **cosa vedi**, **perché** e **cosa fare**, con il luogo in cui intervenire.

Come configurare l'email e la sua email di prova: [Email](email.md).
I messaggi che LibreFolio invia: [Email: collegamenti e messaggi](email_flows/index.md).

---

## 🛠️ Quando non funziona {: #troubleshooting }

Due tipi di problema:

| Cosa vedi | Perché | Dove guardare |
| --- | --- | --- |
| Stato **Non funzionante** non appena apri la scheda **Email** | Una variabile che LibreFolio non può usare | [Problemi di configurazione](#configuration-problems) |
| L'errore appare solo quando invii un'email | Il server SMTP rifiuta l'email o non risponde | [Errori di invio](#sending-errors) |

Una configurazione che non può essere usata disattiva solo l'email: il server si avvia come al solito e tutto il resto funziona.

Dove intervenire, nelle tabelle di questa pagina:

| Dove | Cosa | Dopo |
| --- | --- | --- |
| **`.env`** — il file `.env` di LibreFolio ([dove si trova](email.md#where-it-lives)) | Le variabili `LIBREFOLIO_SMTP_…` e `LIBREFOLIO_PUBLIC_URL` | Riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`. |
| **Server SMTP** — il server o il provider | Login, mittenti consentiti, certificato, relay | Prova di nuovo l'email di prova. |
| **Interfaccia** — **Impostazioni › Amministrazione › Email**, [Profilo](../user/settings/profile/index.md), [Utenti e inviti](users/accounts.md#actions) | Stato, email di prova, il tuo indirizzo, gli account | Nessun riavvio. |
| **Log** | La risposta esatta del server e il codice | [Cosa dice il log](#logs): dove leggerlo. |

### ⚙️ Problemi di configurazione {: #configuration-problems }

**Dove: il file `.env` di LibreFolio.** La scheda **Email** indica il nome della variabile; il codice è nel log, subito dopo `Starting LibreFolio`.
Dopo ogni correzione: riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`.

| Cosa vedi (scheda) | Codice | Perché | Cosa fare |
| --- | --- | --- | --- |
| `LIBREFOLIO_SMTP_HOST` non è un nome di server valido… | `SMTP_HOST_INVALID` | Non è solo un nome o un indirizzo IP | `smtp.example.com`, non `smtp://smtp.example.com`, `smtp.example.com:587` o `user@smtp.example.com`. La porta va in `LIBREFOLIO_SMTP_PORT`; un indirizzo IPv6 senza parentesi quadre. |
| `LIBREFOLIO_SMTP_TLS` deve essere starttls, tls o none. | `SMTP_TLS_INVALID` | Parola non consentita | Una delle tre. Crittografia dal primo byte, porta 465: `tls`. |
| `LIBREFOLIO_SMTP_PORT` deve essere un numero intero da 1 a 65535. | `SMTP_PORT_INVALID` | Fuori intervallo o non numerico | Solo cifre, oppure rimuovi la riga: si applica la porta della modalità. |
| Il file della password indicato da `LIBREFOLIO_SMTP_PASSWORD_FILE` non può essere letto. | `SMTP_PASSWORD_UNREADABLE` | Il file non esiste in quel percorso (con Docker, il percorso dentro il container), l'utente che esegue LibreFolio non può leggerlo, è vuoto o formato solo da spazi, non è UTF-8, o è più grande di 64 KiB | Il log dice quale: file system o percorso. |
| `LIBREFOLIO_SMTP_USER` è impostata da sola… (o `LIBREFOLIO_SMTP_PASSWORD`) | `SMTP_CREDENTIALS_INCOMPLETE` | Utente senza password o viceversa. Una password da `LIBREFOLIO_SMTP_PASSWORD_FILE` vale come `LIBREFOLIO_SMTP_PASSWORD` | Entrambe, o nessuna. |
| `LIBREFOLIO_SMTP_FROM` manca… | `SMTP_FROM_MISSING` | Obbligatoria appena imposti un server | Aggiungi il mittente. |
| `LIBREFOLIO_SMTP_FROM` deve essere un solo indirizzo… | `SMTP_FROM_INVALID` | Elenco o interruzione di riga | Un solo indirizzo, con o senza nome: `LibreFolio <noreply@example.com>`. |
| `LIBREFOLIO_SMTP_REPLY_TO` deve essere un solo indirizzo. | `SMTP_REPLY_TO_INVALID` | Stessa regola del mittente | Un solo indirizzo, oppure rimuovi la riga. |
| `LIBREFOLIO_SMTP_MAX_PER_HOUR` deve essere un numero intero di almeno 1. | `SMTP_MAX_PER_HOUR_INVALID` | Non è un numero intero ≥ 1 | Solo cifre, almeno `1`. Per fermare l'invio, rimuovi invece `LIBREFOLIO_SMTP_HOST`. |
| `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` deve essere un numero intero di almeno 1. | `SIGNUP_EMAILS_PER_ADDRESS_INVALID` | Non è un numero intero ≥ 1. Come le altre, disattiva l'email finché non correggi il valore; il server si avvia comunque | Solo cifre, almeno `1`, oppure rimuovi la riga: predefinito `20`. |

### 📤 Errori di invio {: #sending-errors }

L'email di prova, in **Impostazioni › Amministrazione › Email**, dice perché non è partita.
La risposta esatta del server è nel log ([Cosa dice il log](#logs)).

| Cosa vedi (email di prova) | Codice | Perché | Cosa fare — dove |
| --- | --- | --- | --- |
| LibreFolio non riesce a raggiungere il server SMTP… | `CONNECTION_FAILED` | Nome del server, porta o firewall. Il nome è risolto da dove gira LibreFolio: in un container, `localhost` è il container stesso | **`.env`**: `LIBREFOLIO_SMTP_HOST`, `LIBREFOLIO_SMTP_PORT`. **Rete**: un firewall che rifiuta la connessione. |
| La connessione sicura non è riuscita… | `TLS_FAILED` | Modalità e porta non vanno insieme; con `starttls` il server non offre la crittografia; certificato non valido o non rilasciato per il nome in `LIBREFOLIO_SMTP_HOST` (autofirmato, o un IP al posto del nome, fallisce) | **`.env`**: `starttls` con 587, `tls` con 465; in `LIBREFOLIO_SMTP_HOST` il nome del certificato. **Server SMTP**: un certificato valido. |
| Il server SMTP ha rifiutato il login… | `AUTH_FAILED` | Utente o password errati. Un server senza login rifiuta il login | **`.env`**: utente e password; con un provider, una password per l'app. Server senza login: rimuovi entrambi. |
| Il server SMTP ha rifiutato l'indirizzo del mittente… | `SENDER_REFUSED` | Il server accetta solo gli indirizzi con cui il tuo account può inviare. Senza un utente, può comunque richiedere un login | **`.env`**: in `LIBREFOLIO_SMTP_FROM` uno di quegli indirizzi, oppure aggiungi il login. |
| Il server SMTP ha rifiutato il tuo indirizzo. | `RECIPIENT_REFUSED` | L'email del tuo account. Senza un login, un server può rifiutarsi di inoltrare verso altri domini: la risposta nel log lo dice | **Interfaccia**: il tuo indirizzo in [Profilo](../user/settings/profile/index.md). **Server SMTP**: il relay. |
| Il server SMTP non ha risposto in tempo. | `TIMEOUT` | Oltre i 20 secondi che LibreFolio attende per ogni passaggio: un firewall che scarta la connessione senza rifiutarla, oppure `starttls` sulla porta 465 | **`.env`**: la coppia modalità/porta. **Rete**: il firewall. |
| Il server SMTP non ha accettato il messaggio. | `SEND_FAILED` | Il server ha rifiutato il messaggio stesso. Le lettere non ASCII prima della `@`, come `zoë@example.com`, richiedono SMTPUTF8: senza, l'email non lascia mai LibreFolio e il log riporta `SMTPNotSupportedError` | **Log**: la risposta del server dice perché. **Server SMTP**: SMTPUTF8, o un indirizzo ASCII. |
| Il limite orario di … email è raggiunto… (stato), oppure Il limite orario delle email è raggiunto: riprova tra … min. (prova) | `EMAIL_RATE_LIMITED` | Massimo dell'ora raggiunto | Attendi i minuti mostrati. Per aumentare il limite, **`.env`**: alza `LIBREFOLIO_SMTP_MAX_PER_HOUR` e riavvia. |
| L'email è disattivata o non funzionante su questa istanza. | `EMAIL_UNAVAILABLE` | La configurazione è cambiata da quando hai caricato la scheda, per esempio dopo un riavvio | **Interfaccia**: la scheda ora mostra lo stato e il suo problema. |
| L'indirizzo del tuo account non è un indirizzo email valido. | `EMAIL_RECIPIENT_INVALID` | L'email del tuo account | **Interfaccia**: correggilo in [Profilo](../user/settings/profile/index.md). |
| Non è stato possibile inviare l'email di prova. | — | Nessuna risposta nota, per esempio un errore di rete | Ricarica la pagina e guarda il **log**. |
| Email di prova inviata al tuo indirizzo…, ma non arriva nulla | — | Il server ha accettato: da lì in poi, la consegna è compito suo. Un mittente su un dominio che non autorizza quel server può essere respinto o finire nello spam lungo il percorso | Cartella spam, poi i **log del server o del provider**. |

**Non è stato possibile leggere lo stato dell'email.**: la scheda non ha raggiunto il server. Ricarica; se persiste, guarda il log.

**Invia per email**, nelle finestre di invito e di reimpostazione, dice perché un collegamento non è partito:

| Cosa vedi (finestra) | Codice | Perché | Cosa fare — dove |
| --- | --- | --- | --- |
| L'email è disattivata o non funzionante su questa istanza. | `EMAIL_UNAVAILABLE` | La configurazione è cambiata da quando hai aperto la finestra, per esempio dopo un riavvio | **Interfaccia**: [Impostazioni › Amministrazione › Email](email.md#email-tab). |
| Le email non possono portare collegamenti: LIBREFOLIO_PUBLIC_URL non è impostata, o non può iniziare un collegamento. | `EMAIL_LINKS_UNAVAILABLE` | Manca l'inizio dei collegamenti | **`.env`**: imposta `LIBREFOLIO_PUBLIC_URL`, poi riavvia ([Email con un collegamento](email_flows/public_url.md#public-url)). |
| Questo collegamento non funziona più: creane uno nuovo. | `EMAIL_LINK_INVALID` | Collegamento scaduto, usato o revocato | **Interfaccia**: crea un nuovo collegamento e invia quello. |
| L'account non è attivo: attivalo prima di inviargli un collegamento di reimpostazione. | `EMAIL_ACCOUNT_INACTIVE` | Account disattivato | **Interfaccia**: **Riattiva** in [Utenti e inviti](users/accounts.md#actions); oppure **riga di comando**: `user activate` ([CLI](cli_tools/index.md)). Poi invia di nuovo il collegamento. |
| Inserisci l'indirizzo a cui inviare l'invito. | `EMAIL_RECIPIENT_REQUIRED` | L'invito non contiene alcun indirizzo | **Interfaccia**: digitane uno in **Invia a**. |
| Questo non è un singolo indirizzo email valido. | `EMAIL_RECIPIENT_INVALID` | Indirizzo non valido. Per una reimpostazione, è quello dell'account stesso | **Interfaccia**: correggi **Invia a**. Per la reimpostazione, copia invece il collegamento. |
| Il limite orario delle email è raggiunto: riprova tra … min. | `EMAIL_RATE_LIMITED` | Massimo dell'ora raggiunto | Attendi i minuti mostrati. Per aumentare il limite, **`.env`**: alza `LIBREFOLIO_SMTP_MAX_PER_HOUR` e riavvia. |
| Il server SMTP ha rifiutato l'indirizzo del destinatario. | `RECIPIENT_REFUSED` | L'indirizzo del collegamento: **Invia a** per un invito, l'email dell'account per una reimpostazione. Senza un login, un server può rifiutarsi di inoltrare verso altri domini | **Interfaccia**: l'indirizzo. **Log**: la risposta del server. **Server SMTP**: il relay. |
| Gli altri messaggi dell'email di prova | `CONNECTION_FAILED`, `TLS_FAILED`, `AUTH_FAILED`, … | Come nella tabella sopra | Come nella tabella sopra. |
| Non è stato possibile inviare l'email. | — | Nessuna risposta nota, per esempio un errore di rete | Ricarica la pagina e guarda il **log**. |

`EMAIL_RECIPIENT_NOT_ALLOWED` (un altro indirizzo per un collegamento di reimpostazione) arriva solo dall'API: la finestra non lo restituisce mai.

### 📜 Cosa dice il log {: #logs }

**Dove leggerlo:**

| Installazione | Comando o file |
| --- | --- |
| Docker | `docker compose logs librefolio` |
| Sull'host | `logs/librefolio.log` nella cartella dei dati ([Struttura del filesystem](filesystem.md)); il server lo stampa anche nella console |

A ogni avvio, subito dopo `Starting LibreFolio`, il server controlla la configurazione, email inclusa ([Controlli all'avvio](configuration_security/startup_checks.md#startup-checks)): una configurazione che non può essere usata (le prime due righe sotto), `none` verso un server fuori dalla tua rete locale (una riga), `LIBREFOLIO_PUBLIC_URL` mancante o non valida (una riga).
Nessuna di queste ferma l'avvio.
Gli stessi tre controlli sono in **Impostazioni › Amministrazione › Sicurezza**, riletti quando ne fai richiesta; un esito rimanda alla [scheda Email](email.md#email-tab) (vedi «Sicurezza» in [Impostazioni globali](settings/index.md)).

**Avvio e invio**

| Il log dice | Livello | Quando |
| --- | --- | --- |
| `Email configuration cannot be used: email stays off` | `error` | Una variabile non può essere usata. Una volta per processo del server, all'avvio, con `variable`, `problem` (il codice) e `reason`: la regola che infrange, o perché il file della password non può essere letto. |
| `LIBREFOLIO_SMTP_… cannot be used (SMTP_…): email stays off until it is fixed` | `error` | All'avvio, dopo la riga sopra, con `check` impostato a `email.smtp`: i controlli all'avvio riportano lo stesso problema. |
| `LIBREFOLIO_SMTP_TLS=none with …: emails, their links and the SMTP password travel unencrypted; use starttls or tls` | `warning` | All'avvio, con `check` impostato a `email.smtp_encryption`: `none` verso un server fuori dalla tua rete locale, che la riga nomina ([Note di sicurezza](#security)). |
| `LIBREFOLIO_PUBLIC_URL is not set: emails work, but none with a link (forgotten password, invitation, reset) can go out` | `info` | All'avvio, con `check` impostato a `email.links`: l'email funziona, ma `LIBREFOLIO_PUBLIC_URL` non è impostata ([Email con un collegamento](email_flows/public_url.md#public-url)). |
| `LIBREFOLIO_PUBLIC_URL cannot start a link (it needs http:// or https:// and a host, with no user name, password, ? or #): no email with a link (forgotten password, invitation, reset) can go out` | `warning` | All'avvio, con `check` impostato a `email.links`: l'email funziona, ma la variabile non può iniziare un collegamento ([Email con un collegamento](email_flows/public_url.md#public-url)). |
| `Email sent` | `info` | Il server ha accettato un'email; `kind` dice quale: `test`, `invite`, `password_reset`, `email_verification`, `admin_setup` (il link di configurazione dell'amministratore iniziale), `email_changed`, `email_change_confirmation` (il nuovo indirizzo del proprietario) o `email_change_request` (un cambio richiesto dal Profilo: la conferma e l'avviso). |
| `Email not sent` | `warning` | Il server ha rifiutato l'email o non ha risposto: `code`, come in [Errori di invio](#sending-errors), e `detail`, la risposta del server stesso, l'indizio più preciso. |
| `Email not sent: the hourly limit of the instance is reached` | `warning` | Il limite orario ha fermato un'email; `retry_after` è in secondi. |
| `Test email sent by an administrator` | `info` | È partita un'email di prova, con `admin_id` e `language`. |
| `Link emailed by an administrator` | `info` | Un amministratore ha inviato un collegamento per email: `admin_id`, `purpose` (`invite` o `password_reset`), `token_id`, lo `user_id` dell'account per un collegamento di reimpostazione, e `language`. |

**Password dimenticate**

| Il log dice | Livello | Quando |
| --- | --- | --- |
| `Forgotten password: reset link emailed` | `info` | È partito un collegamento di reimpostazione: `user_id`, `token_id` e `language`. |
| `Forgotten password: no active account matches, nothing sent` | `info` | Nessun account attivo ha quel nome utente o indirizzo email. Ciò che è stato digitato non viene mai registrato nel log. |
| `Forgotten password: the account had a reset link moments ago, nothing sent` | `info` | I limiti dell'account: un collegamento di reimpostazione meno di 5 minuti fa, o 3 nell'ultima ora; con `user_id`. |
| `Forgotten password: an administrator's reset link is still live, nothing sent` | `info` | Una richiesta non annulla mai un collegamento dato da un amministratore; con `user_id`. |
| `Forgotten password: the hourly limit of the instance is reached, nothing sent` | `warning` | Il limite orario è stato raggiunto dopo la risposta; con `user_id`. |
| `Forgotten password: the mailbox had reset emails moments ago, nothing sent` | `info` | Quella casella aveva già 3 email di reimpostazione nell'ultima ora, comprese quelle che non sono partite; con `user_id`. |
| `Forgotten password: another request won the race, nothing sent` | `info` | Due richieste per l'account nello stesso momento: l'altra invia l'email; con `user_id`. |
| `Forgotten password: the client address had its emails moments ago, nothing sent` | `info` | L'indirizzo del client ha esaurito le sue `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` email (20 per impostazione predefinita) nell'ora; il collegamento appena creato viene scartato; con `user_id`. |
| `Forgotten password: no email sent` | `warning` | L'email o `LIBREFOLIO_PUBLIC_URL` hanno smesso di funzionare dopo la risposta, o l'email è stata rifiutata: `reason` e `code` dicono quale. Il collegamento creato viene revocato. |
| `Forgotten password: the request failed` | `error` | Un errore inatteso, con il suo tipo in `error` e nient'altro: nessun dettaglio della richiesta arriva al log. |

Ogni collegamento di reimpostazione lascia anche una riga `Password reset link created`, con `user_id`, `token_id` e, se l'ha creato un amministratore, `created_by_user_id`.

**Verifica dell'email**

| Il log dice | Livello | Quando |
| --- | --- | --- |
| `Registration waits for email verification` | `info` | Un nuovo account attende il suo collegamento; con `user_id`. La riga `User registered` della stessa registrazione ha `waits_for_email` impostato a true. |
| `Verification email held: address limit or instance budget reached` | `info` | L'indirizzo aveva già ricevuto le sue `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` email (20 per impostazione predefinita) nell'ora, o il limite orario dell'istanza è esaurito: l'account attende senza la sua email, e la pagina di login lo dice al proprietario; con `user_id`. |
| `Verification link emailed` | `info` | È partito un collegamento di verifica: `user_id`, `token_id` e `language`. |
| `Verification email: not sent` | `warning` | L'email di una registrazione non è partita: `reason` e `code` dicono perché. La pagina aveva detto che l'email era in arrivo: solo questa riga dice che non è partita. L'account attende ancora; il proprietario può chiedere di nuovo il collegamento. |
| `Verification email: the account no longer waits, nothing sent` | `info` | Un amministratore ha attivato, disattivato o eliminato l'account prima che l'email partisse; con `user_id`. |
| `Verification email: the request failed` | `error` | Un errore inatteso, con il suo tipo in `error` e lo `user_id`, nient'altro. |
| `Login refused: email not verified` | `info` | Un account in attesa ha effettuato il login con la password giusta; con `user_id`. |
| `Verification resend refused: wrong credentials` | `warning` | Richiesta di un nuovo collegamento di verifica con una password errata, o per un account che non esiste. Né ciò che è stato digitato né l'indirizzo vengono registrati nel log. |
| `Email verified` | `info` | Il proprietario ha confermato nella pagina del collegamento: l'account è attivo; `user_id` e `token_id`. |
| `Email verification refused: the link's email did not go out` | `info` | Conferma con un collegamento la cui email LibreFolio ha registrato come non inviata: l'account attende ancora, e **Invia di nuovo il collegamento** funziona. |
| `Email verification refused: the link was sent to another address` | `info` | L'indirizzo dell'account è cambiato dopo l'invio del collegamento: quel collegamento smette di funzionare. |

**Cambio di indirizzo email**

| Il log dice | Livello | Quando |
| --- | --- | --- |
| `Email change notice sent to the previous address` | `info` | L'avviso è andato al vecchio indirizzo. La riga ha `user_id` e `language`, nessuno dei due indirizzi. |
| `Email change notice sent to the new address` | `info` | La conferma è andata al nuovo indirizzo. La riga ha `user_id` e `language`, nessuno dei due indirizzi. |
| `Email change notice: email is off, nothing sent` | `info` | L'email è disattivata: nulla da inviare, nulla di sbagliato. |
| `Email change notice: past its limits, nothing sent` | `info` | L'account aveva già 3 cambi con email nell'ora: il cambio è andato a buon fine, le sue due email no. Con `user_id`. |
| `Email change notice: the previous mailbox is past its limit, not sent there` | `info` | La vecchia casella aveva già 3 di queste email nell'ora: l'avviso non è partito, la conferma al nuovo indirizzo può ancora partire. Con `user_id`. |
| `Email change notice: the new mailbox is past its limit, not sent there` | `info` | Lo stesso, per la nuova casella e la sua conferma. Con `user_id`. |
| `Email change notice: the account no longer exists, nothing sent` | `info` | L'account è stato eliminato prima che l'email partisse. |
| `Email change notice: not sent` | `warning` | L'email è configurata ma non può essere usata ora, il limite orario è raggiunto, un indirizzo non è un semplice indirizzo, o l'invio è fallito: `reason` e `code` dicono quale, e `recipient` (`previous` o `new`) quale delle due email, quando è una di esse. |
| `Email change notice: the request failed` | `error` | Un errore inatteso, con il suo tipo in `error` e lo `user_id`, nient'altro. |

Nessuna di queste righe contiene la password SMTP, il contenuto di un'email, un collegamento o la sua parte segreta, ciò che qualcuno ha digitato per chiedere un collegamento di reimpostazione o di verifica, o l'indirizzo completo del destinatario: solo il suo dominio, in `recipient_domain`.
Anche la risposta del server è mascherata, perché spesso cita l'indirizzo rifiutato: `550 5.1.1 <***@example.com>: Recipient address rejected`.
Le righe di un cambio di email non nominano né il vecchio né il nuovo indirizzo.

---

## 🔒 Note di sicurezza {: #security }

- **`starttls` non ripiega mai sul testo in chiaro.** Un server che non offre la crittografia non riceve né la password né il messaggio: l'email di prova fallisce con `TLS_FAILED`.
- **Il certificato viene sempre controllato**, con `starttls` e con `tls`: nessuna opzione lo salta.
- **`none` invia tutto in chiaro**: messaggi, collegamenti e la password SMTP. Usalo solo per un relay sulla tua macchina o rete. Verso qualsiasi altro server, Impostazioni › Amministrazione › Email mostra un avviso: *Le email, i loro collegamenti e la password SMTP viaggiano non crittografati verso un server fuori dalla rete locale*; anche il log di avvio ne ha uno ([Cosa dice il log](#logs)).
- **Tieni la password in un file segreto** (`LIBREFOLIO_SMTP_PASSWORD_FILE`) che solo l'utente che esegue LibreFolio può leggere, fuori da `.env` e fuori dalla cartella dei dati. Usa una password per l'app, o un account solo per LibreFolio, che puoi revocare autonomamente.
- **I collegamenti provengono solo da `LIBREFOLIO_PUBLIC_URL`**, mai da una richiesta: nessuno può far sì che LibreFolio invii a uno dei tuoi utenti un collegamento a un sito di terzi ([Email con un collegamento](email_flows/public_url.md#public-url)).
- **Un collegamento di verifica va solo all'indirizzo dell'account**, e nessuno lo vede, amministratore incluso. **Invia di nuovo il collegamento** chiede la password dell'account, come il login, e un nuovo collegamento disabilita i precedenti.
- **I nomi restano su una sola riga.** Nome utente, nome dell'invitante e nome dell'istanza finiscono in un'email su una sola riga: i caratteri di controllo e le interruzioni di riga diventano spazi, i controlli bidirezionali vengono rimossi. Un nome utente costruito ad arte non può né aggiungere righe a un'email né mascherare il suo testo.
- **Nessuna parola di uno sconosciuto in un'email.** La reimpostazione della password, la verifica dell'email e le due email di un cambio di indirizzo possono essere inviate, da chi non è amministratore, a un indirizzo di sua scelta. Queste email si aprono con un semplice «Salve,», senza il nome utente, l'avviso non mostra alcuna parte del nuovo indirizzo e la conferma al nuovo indirizzo nessuna del vecchio: LibreFolio non risolve i domini, quindi anche la fine di un indirizzo è scelta liberamente. Un collegamento di reimpostazione che invii per email è scritto allo stesso modo; il nome utente appare una volta aperto il collegamento. Solo l'email di prova e il collegamento di configurazione dell'amministratore iniziale salutano per nome: li invii tu, o chi gestisce il server.
- **Le password dimenticate non dicono a nessuno quali account esistono**: la stessa risposta per tutti, la ricerca dopo la risposta, e limiti per indirizzo, per nome utente o indirizzo email, per casella e per account ([Password dimenticate](email_flows/forgot_password.md#forgot-password)).
- **Cambiare l'indirizzo email di un account richiede la sua password attuale.** Senza di essa, basterebbe un momento dentro la sessione di qualcuno (un cookie di sessione rubato, un computer lasciato sbloccato) per mettere il proprio indirizzo sull'account e poi reimpostarne la password: la reimpostazione via email esiste solo insieme a questa regola. Quando l'email funziona, anche il vecchio indirizzo riceve un avviso, e il nuovo una conferma ([Cambi di indirizzo email](email_flows/email_change.md#email-change-notice)).
- **Il limite orario** limita ciò che l'istanza può inviare, qualunque cosa accada: alzalo solo quanto ti serve.

??? info "🏠 Cosa si intende per la tua rete locale — quando appare l'avviso"

    LibreFolio giudica `LIBREFOLIO_SMTP_HOST` così com'è scritto, senza risolvere il nome. Per locale si intende:

    - `localhost`, o un nome senza punto, come un servizio Docker Compose (`smtp-relay`) o una
      macchina della tua LAN;
    - un nome che termina in `.local`, `.lan`, `.home.arpa`, `.internal` o `.localhost`;
    - un indirizzo di loopback, privato o link-local, come `127.0.0.1`, `192.168.1.10` o
      `fd00::25`, o un indirizzo Tailscale (`100.64.0.0/10`, `fd7a:115c:a1e0::/48`).

    Qualsiasi altro server riceve l'avviso, anche uno sulla tua rete conosciuto con un nome completo come
    `relay.example.com`. Anche un nome Tailscale come `relay.tailnet.ts.net` lo riceve, mentre il suo
    indirizzo `100.x` no.

---

## 🔗 Correlati

- 📄 **[Email](email.md)** — Dove si trova la configurazione, Le variabili, Esempi, …
- 📄 **[Email: collegamenti e messaggi](email_flows/index.md)** — Email con un collegamento, Collegamenti inviati da un amministratore, Password dimenticate, …
