# 📜 Cosa dice il log {: #logs }

**Dove leggerlo:**

| Installazione | Comando o file |
| --- | --- |
| Docker | `docker compose logs librefolio` |
| Sull'host | `logs/librefolio.log` nella cartella dei dati ([Struttura del filesystem](../filesystem.md)); il server lo stampa anche nella console |

A ogni avvio, subito dopo `Starting LibreFolio`, il server controlla la configurazione, email inclusa ([Controlli all'avvio](../configuration_security/startup_checks.md#startup-checks)). Nessuno di questi controlli ferma l'avvio:

- una configurazione che non può essere usata: le prime due righe sotto;
- `none` verso un server fuori dalla tua rete locale: una riga;
- `LIBREFOLIO_PUBLIC_URL` mancante o non valida: una riga.

Gli stessi tre controlli sono in **Impostazioni › Amministrazione › Sicurezza**, riletti quando ne fai richiesta; un esito rimanda alla [scheda Email](../email/email_tab.md#email-tab) (vedi «Sicurezza» in [Impostazioni globali](../settings/security_tab.md)).

**Avvio e invio**

| Il log dice | Livello | Quando |
| --- | --- | --- |
| `Email configuration cannot be used: email stays off` | `error` | Una variabile non può essere usata. Una volta per processo del server, all'avvio, con `variable`, `problem` (il codice) e `reason`: la regola che infrange, o perché il file della password non può essere letto. |
| `LIBREFOLIO_SMTP_… cannot be used (SMTP_…): email stays off until it is fixed` | `error` | All'avvio, dopo la riga sopra, con `check` impostato a `email.smtp`: i controlli all'avvio riportano lo stesso problema. |
| `LIBREFOLIO_SMTP_TLS=none with …: emails, their links and the SMTP password travel unencrypted; use starttls or tls` | `warning` | All'avvio, con `check` impostato a `email.smtp_encryption`: `none` verso un server fuori dalla tua rete locale, che la riga nomina ([Note di sicurezza](security.md#security)). |
| `LIBREFOLIO_PUBLIC_URL is not set: emails work, but none with a link (forgotten password, invitation, reset) can go out` | `info` | All'avvio, con `check` impostato a `email.links`: l'email funziona, ma `LIBREFOLIO_PUBLIC_URL` non è impostata ([Email con un collegamento](../email_flows/public_url.md#public-url)). |
| `LIBREFOLIO_PUBLIC_URL cannot start a link (it needs http:// or https:// and a host, with no user name, password, ? or #): no email with a link (forgotten password, invitation, reset) can go out` | `warning` | All'avvio, con `check` impostato a `email.links`: l'email funziona, ma la variabile non può iniziare un collegamento ([Email con un collegamento](../email_flows/public_url.md#public-url)). |
| `Email sent` | `info` | Il server ha accettato un'email; `kind` dice quale: `test`, `invite`, `password_reset`, `email_verification`, `admin_setup` (il link di configurazione dell'amministratore iniziale), `email_changed`, `email_change_confirmation` (il nuovo indirizzo del proprietario), `email_change_request` (un cambio richiesto dal Profilo: la conferma e l'avviso), `instance_restored` (al proprietario di un'istanza gestita che [ha tenuto la password del backup](../backup_restore/restore_app.md#restore-owner)) oppure, con un [provider di accesso](../configuration_accounts/sso.md#sso), `provider_sign_in` e `no_way_in` (le risposte a una password dimenticata), `provider_linked` (un account è stato collegato) e `provider_email_changed` (l'indirizzo è cambiato lì). |
| `Email not sent` | `warning` | Il server ha rifiutato l'email o non ha risposto: `code`, come in [Errori di invio](sending.md#sending-errors), e `detail`, la risposta del server stesso, l'indizio più preciso. |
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
| `Forgotten password: the account cannot use a password here, told to use the sign-in provider` | `info` | Nessun link di reimpostazione: l'email dice di entrare dal [provider](../configuration_accounts/sso.md#sso); con `user_id` e `language`. |
| `Forgotten password: the account has no way in, told to ask an administrator` | `info` | L'account non ha né password né collegamento al provider: l'email dice a chi chiedere; con `user_id` e `language`. |
| `Forgotten password: the account cannot use a password here, nothing sent` | `info` | L'account ha una password [chiusa](../configuration_accounts/password_login.md#password-login) e nessun collegamento al provider; con `user_id`. |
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
| `Email verified by the sign-in provider` | `info` | Un account che attendeva il suo collegamento è entrato dal [provider](../configuration_accounts/sso.md#sso), che aveva già verificato l'indirizzo; con `user_id`. |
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
| `The instance owner's link was not sent: repair the email and run user owner-link` | `warning` | Su un'istanza gestita, il link per il nuovo indirizzo del proprietario, o per la sua password dopo un ripristino, non è partito: `reason` dice perché ([Inviare di nuovo il link del proprietario](../users/command_line/owner_link.md#owner-link)). Il link non è nella riga. |
| `Notice of the restore emailed to the instance owner` | `info` | Su un'istanza gestita, il proprietario [ha tenuto la password del backup](../backup_restore/restore_app.md#restore-owner): l'email che lo dice è partita. Con `user_id`. |
| `The notice of the restore was not sent to the instance owner` | `warning` | Quell'email non è partita: `reason` e `code` dicono perché. Il ripristino è fatto, e la password funziona. |
| `Email change notice sent to the previous address` | `info` | L'avviso è andato al vecchio indirizzo. La riga ha `user_id` e `language`, nessuno dei due indirizzi. |
| `Email change notice sent to the new address` | `info` | La conferma è andata al nuovo indirizzo. La riga ha `user_id` e `language`, nessuno dei due indirizzi. |
| `Email change notice: email is off, nothing sent` | `info` | L'email è disattivata: nulla da inviare, nulla di sbagliato. |
| `Email change notice: past its limits, nothing sent` | `info` | L'account aveva già 3 cambi con email nell'ora: il cambio è andato a buon fine, le sue due email no. Con `user_id`. |
| `Email change notice: the previous mailbox is past its limit, not sent there` | `info` | La vecchia casella aveva già 3 di queste email nell'ora: l'avviso non è partito, la conferma al nuovo indirizzo può ancora partire. Con `user_id`. |
| `Email change notice: the new mailbox is past its limit, not sent there` | `info` | Lo stesso, per la nuova casella e la sua conferma. Con `user_id`. |
| `Email change notice: the account no longer exists, nothing sent` | `info` | L'account è stato eliminato prima che l'email partisse. |
| `Email change notice: not sent` | `warning` | L'email è configurata ma non può essere usata ora, il limite orario è raggiunto, un indirizzo non è un semplice indirizzo, o l'invio è fallito: `reason` e `code` dicono quale, e `recipient` (`previous` o `new`) quale delle due email, quando è una di esse. |
| `Email change notice: the request failed` | `error` | Un errore inatteso, con il suo tipo in `error` e lo `user_id`, nient'altro. |

**Account collegato al provider di accesso**

L'avviso che dice a un account che è stato collegato al [provider](../configuration_accounts/sso.md#sso). Il collegamento resta, qualunque cosa succeda alla sua email.

| Il log dice | Livello | Quando |
| --- | --- | --- |
| `Link notice sent` | `info` | L'avviso è partito; con `user_id` e `language`. |
| `Link notice: email is off, nothing sent` | `info` | L'email è disattivata: niente da inviare, niente che non va. |
| `Link notice: the account no longer exists, nothing sent` | `info` | L'account è stato eliminato prima che l'email partisse. |
| `Link notice: the mailbox is past its limit, nothing sent` | `info` | La casella ha già avuto le sue email dell'ora; con `user_id`. |
| `Link notice: not sent` | `warning` | L'email non si può usare adesso, o l'invio non è riuscito: `reason` e `code` dicono quale dei due. |
| `Link notice: the request failed` | `error` | Un errore inatteso, con il suo tipo in `error` e lo `user_id`, nient'altro. |

Nessuna di queste righe contiene:

- la password SMTP, il contenuto di un'email, un collegamento o la sua parte segreta;
- ciò che qualcuno ha digitato per chiedere un collegamento di reimpostazione o di verifica;
- l'indirizzo completo del destinatario: solo il suo dominio, in `recipient_domain`.

Anche la risposta del server è mascherata, perché spesso cita l'indirizzo rifiutato: `550 5.1.1 <***@example.com>: Recipient address rejected`.
Le righe di un cambio di email non nominano né il vecchio né il nuovo indirizzo.
