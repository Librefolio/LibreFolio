# 👤 Gestire gli utenti {: #manage-users }

**Sull'host** o **in Docker con il server in esecuzione** (prima o seconda forma della tabella sopra): questi comandi scrivono direttamente nel database, quindi funzionano anche mentre il server è in esecuzione.

Nell'app, gli amministratori gestiscono account e inviti in **Impostazioni › Amministrazione › Utenti** ([Utenti e inviti](index.md)). La riga di comando serve per un server senza browser, o per superare il [limite utenti](../configuration_accounts/user_limit.md#user-limit).

---

## ➕ Creare ed elencare utenti {: #create-and-list-users }

```bash
# Crea un account amministratore
pipenv run ./dev.py user create <username> <email> <password>

# Crea un account normale
pipenv run ./dev.py user create <username> <email> <password> --role user

# Elenca tutti gli utenti: ID, nome utente, email, attivo, amministratore
pipenv run ./dev.py user list
```

`user list` stampa, per ogni account: ID, nome utente, email, attivo, amministratore.

- 👑 `user create` crea un **amministratore**; con `--role user`, un account normale. Le persone possono anche registrarsi da sole: **Registrati qui** nella pagina di accesso mentre la **Registrazione** è **Aperta** (su una nuova istanza, anche finché non esiste il primo account), oppure con un [link di invito](#invite) ([Chi può registrarsi](../settings/registration.md#registration)).
- 🔒 Password: stesse regole dell'app e dell'API. Almeno 8 caratteri, con una lettera maiuscola, una minuscola, una cifra e un simbolo. Contano lettere e cifre di qualsiasi alfabeto (`É`, `é`); un simbolo è qualsiasi carattere che non sia una lettera, un numero o uno spazio (`!`, `_`, `€`). Una password non valida non cambia nulla: il comando stampa `Password does not meet security requirements:` e una riga per ogni regola non rispettata, a partire dal codice della regola (`digit: the password must contain a digit`), poi esce con `1`.
- 🔤 Nome utente: da 3 a 50 caratteri, senza `@` (all'accesso, qualsiasi cosa contenga `@` viene letta come indirizzo email). Spazi, lettere accentate, `.`, `_`, `-`, `+` vanno bene. Errori, ciascuno con uscita `1` e senza cambiare nulla: `A username cannot contain @: the sign-in reads it as an email address`; `A username must be 3 to 50 characters long`; `Username already taken`; `Email already registered` se un altro account ha quell'indirizzo, o l'indirizzo è il nome utente di un altro account ([`user set-email`](#set-email)), indipendentemente dalle maiuscole.
- 📏 Al [limite utenti](../configuration_accounts/user_limit.md#user-limit), `user create` avvisa `The instance is at its limit (LIBREFOLIO_MAX_USERS: 5 of 5 places taken): the command line creates the account anyway`, poi crea l'account: la riga di comando è il modo per superare il limite.

---

## ✉️ Invitare qualcuno {: #invite }

```bash
# Un link di invito per un account normale
pipenv run ./dev.py user invite

# Un invito per un amministratore, con una nota su a chi è destinato
pipenv run ./dev.py user invite --admin --email anna@example.com
```

Il comando stampa un link che funziona una sola volta, per 7 giorni: invialo alla persona, che lo apre e crea il proprio account con il nome utente, l'email e la password che sceglie ([cosa vede](../../user/getting-started/register.md#invitation-link)).

- 👑 `--admin`: il nuovo account è un amministratore; senza, è un account normale.
- ✉️ `--email`: solo una nota su a chi è destinato l'invito; la persona può registrarsi con un altro indirizzo.
- 🌐 Con [`LIBREFOLIO_PUBLIC_URL`](../configuration_accounts/sign_ups.md#accounts) impostata, il link è completo (`https://librefolio.example.com/invite#token=…`). Senza, il comando stampa solo il percorso, `/invite#token=…`, e ricorda di anteporvi l'indirizzo del server (`http://192.168.1.10:6040`). Se la variabile è impostata ma non è un indirizzo `http://` o `https://`, il promemoria dice `LIBREFOLIO_PUBLIC_URL is not valid (…)`, con il motivo. Questo vale per ogni link di questa pagina.
- 🔒 La parte segreta viene dopo `#`: i browser non la inviano mai al server, quindi non finisce nei log del server o del proxy. Invia il link per intero.
- 🚪 Gli inviti funzionano con la **Registrazione** **Aperta** o **Su invito**. Con **Chiusa**, il comando si ferma con `Registration is disabled: invitations cannot be created` ed esce con `1`; anche i link già inviati non funzionano.
- 📏 Un invito occupa un posto del [limite utenti](../configuration_accounts/user_limit.md#user-limit) finché non viene usato o revocato, o finché non scade. Al limite, il comando avvisa, poi crea comunque l'invito.
- ⏳ Nessun comando annulla un invito: un link che nessuno ha usato scade dopo 7 giorni. Prima, **Revoca** nella scheda [Utenti](account_links.md#account-links), oppure tramite l'API: `GET /api/v1/users/account-links` elenca ogni link di account con il suo stato, `DELETE /api/v1/users/account-links/<id>` ne revoca uno aperto.

---

## 🔑 Reimpostare una password o bloccare un account {: #reset-a-password-or-lock-an-account }

```bash
# Imposta una nuova password (stesse regole di sopra)
pipenv run ./dev.py user reset <username> <new_password>

# Blocca un account, poi fallo rientrare
pipenv run ./dev.py user deactivate <username>
pipenv run ./dev.py user activate <username>
```

`reset` cambia subito la password; `deactivate` rifiuta l'account dalla sua richiesta successiva.

- ⏱️ `reset` chiude le sessioni aperte: ogni dispositivo viene disconnesso alla sua richiesta successiva. Per escludere qualcuno in modo definitivo, `deactivate`: riattivare l'account non riporta in vita le sue vecchie sessioni.
- 🔗 `reset` annulla anche qualsiasi [link di reimpostazione](#reset-link) ancora aperto per l'account, chiunque lo abbia creato.
- 👑 `deactivate` rifiuta l'ultimo amministratore attivo: `User '<username>' is the last active administrator: promote or activate another administrator first`, uscita `1`.
- 📏 Al [limite utenti](../configuration_accounts/user_limit.md#user-limit), `activate` di un account disattivato avvisa `… the command line reactivates the account anyway`, poi lo riattiva. Nessun avviso per un account che occupa già il suo posto: uno in attesa della sua email con un link attivo, o l'amministratore iniziale in attesa del suo link di configurazione.
- 📬 Con la verifica email attiva, `activate` fa entrare subito un account in attesa della sua email e `deactivate` termina l'attesa: in entrambi i casi i suoi link di verifica smettono di funzionare (*Verifica email* in [Email](../email/index.md)).
- 🏁 Sull'[amministratore iniziale](../configuration_accounts/initial_admin.md#initial-admin) ancora in attesa del suo link di configurazione, `reset` e `activate` lo configurano senza il link e terminano l'attesa in modo definitivo: i suoi link di configurazione vengono invalidati, compreso quello di `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`, e né [`user setup-link`](#setup-link) né un nuovo `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` gliene danno un altro. `activate` da solo lascia un account attivo di cui nessuno conosce la password, finché `reset` o un [link di reimpostazione](#reset-link) non gliene dà una; `reset` da solo lo lascia inattivo, finché non intervieni con `activate`.
- 🚫 Su quello stesso amministratore in attesa, `deactivate` non configura nulla: annulla il link di configurazione, come fa **Annulla link di configurazione** in [Utenti e inviti](waiting.md#cancel-setup). Stampa `✅ User '<username>' deactivated`; ogni link di configurazione dell'account viene invalidato, compreso quello di `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`, e l'account resta in attesa: [`user setup-link`](#setup-link) gliene dà uno nuovo, e così fa un **nuovo** `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` al successivo avvio. Lo stesso token, a un riavvio, non lo fa: l'istanza lo ha già visto.
- 💬 La schermata **Password dimenticata?** dell'app mostra questo comando per entrambe le installazioni: per Docker la riga `docker compose exec librefolio sh -c 'exec gosu …' sh user reset …` (quella di [`docker exec`](../docker_advanced/commands.md#docker-exec), eseguita come l'utente del server, non come root); per l'host `./dev.py user reset …`, dopo `pipenv shell` o con `pipenv run` davanti. Quando l'istanza può inviare per email un link di reimpostazione, la schermata mostra solo il modulo email, senza i comandi ([Password dimenticate](../email_flows/forgot_password.md#forgot-password)).

---

## 🔗 Inviare un link di reimpostazione password {: #reset-link }

```bash
pipenv run ./dev.py user reset-link <username>
```

Il comando stampa un link: la persona lo apre e sceglie da sola la nuova password, invece di ricevere quella scelta da te con `user reset` ([cosa vede](../../user/getting-started/sign-in.md#password-reset-link)).

- ⏱️ Il link funziona una sola volta, per 30 minuti. Un nuovo link per lo stesso account annulla quelli precedenti; un cambio della password o dell'email dell'account — nel Profilo dell'utente, oppure con `user reset` o `user set-email` — li annulla tutti.
- 🚪 Una volta impostata la nuova password, ogni dispositivo connesso viene disconnesso, come con `user reset`. Creare il link non disconnette nessuno.
- 🌐 Con `LIBREFOLIO_PUBLIC_URL` il link è completo; senza, si ottiene solo il percorso (`/reset-password#token=…`), come per gli [inviti](#invite).

---

## 🔁 Un nuovo link di configurazione per l'amministratore iniziale {: #setup-link }

```bash
pipenv run ./dev.py user setup-link
```

Il comando stampa un nuovo link di configurazione per l'amministratore creato da `LIBREFOLIO_ADMIN_EMAIL` al primo avvio ([L'amministratore iniziale](../configuration_accounts/initial_admin.md#initial-admin)), purché nessuno abbia usato il proprio: la persona lo apre, sceglie la password e viene connessa. Usalo quando il link è scaduto, è andato perso o è stato annullato.

- ⏱️ Il link funziona una sola volta, per 72 ore. I link di configurazione precedenti vengono invalidati, compreso quello di `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`.
- 🚫 Dopo un annullamento — **Annulla link di configurazione** in [Utenti e inviti](waiting.md#cancel-setup), o `user deactivate` sull'amministratore in attesa — l'amministratore è ancora in attesa: questo comando gliene dà uno nuovo.
- 📮 Dopo un nuovo indirizzo per l'amministratore in attesa — `LIBREFOLIO_ADMIN_EMAIL` cambiata prima di un riavvio, oppure [`user set-email`](#set-email) — i suoi link, inviati al vecchio indirizzo, vengono invalidati: questo comando gliene dà uno per quello nuovo. Lo stesso indirizzo scritto con maiuscole diverse per le lettere A-Z non cambia nulla: il link continua a funzionare.
- 🔚 Configurato in un altro modo — `user activate`, o una password da `user reset` o da un [link di reimpostazione](#reset-link) — l'amministratore non è più in attesa: i suoi link vengono invalidati per sempre e il comando si ferma con l'errore qui sotto.
- 🌐 Con `LIBREFOLIO_PUBLIC_URL` il link è completo; senza, si ottiene solo il percorso (`/setup#token=…`), come per gli [inviti](#invite).
- 📧 Il comando stampa solo il link: non invia nessuna email.
- ❌ Senza un amministratore in attesa, il comando si ferma con `No administrator account is waiting for its setup link` ed esce con `1`. Lo stesso se l'amministratore completa la configurazione mentre il comando è in esecuzione: il comando controlla di nuovo poco prima di emettere il link e non ne dà nessuno a un account già configurato.

---

## 📧 Cambiare l'indirizzo email di un account {: #set-email }

```bash
pipenv run ./dev.py user set-email <username> <new_email>
```

Lo stesso cambiamento di una nuova email nel [Profilo](../../user/settings/profile/email-change.md#email-change) dell'utente, senza la sua password: per chi non può cambiare da solo il proprio indirizzo, o per separare due account che ne condividono uno ([Due account con lo stesso indirizzo email](../cli_tools/email_case_conflict.md#email-case-conflict)).

- 🔤 Un indirizzo appartiene a un solo account, indipendentemente dalle maiuscole: `Anna@example.com` e `anna@example.com` sono lo stesso indirizzo. Solo le lettere A-Z vengono confrontate così, non quelle accentate: `Émile@example.com` e `émile@example.com` sono due indirizzi diversi.
- 🚪 Un nuovo indirizzo disconnette l'account da ogni dispositivo, annulla ogni link di reimpostazione password e ogni link di cambio email in sospeso, e viene registrato come non verificato; l'account può comunque accedere. Non tocca la password. Lo stesso indirizzo scritto con maiuscole diverse cambia solo il modo in cui è scritto: nessuno viene disconnesso e resta verificato.
- 👑 Sull'amministratore iniziale ancora in attesa del suo link di configurazione, il nuovo indirizzo invalida anche quel link: l'account resta in attesa, e [`user setup-link`](#setup-link) gliene dà uno nuovo. Finché `LIBREFOLIO_ADMIN_EMAIL` è impostata, ogni avvio del server ridà all'account in attesa quell'indirizzo: cambia anche la variabile, altrimenti il prossimo avvio riporta il vecchio indirizzo e invalida anche il nuovo link.
- ❌ Il comando viene rifiutato, con uscita `1` e senza cambiare nulla: un indirizzo che un altro account ha già, indipendentemente dalle maiuscole (`Email already registered`); un indirizzo che è il nome utente di un altro account, indipendentemente dalle maiuscole (stesso errore: un account creato da una versione precedente può avere una `@` nel nome utente, [Nomi utente con una @](accounts.md#usernames-with-at), e se quel nome è diventato l'indirizzo di qualcuno, l'accesso, che legge prima un indirizzo, non troverebbe più quell'account); un indirizzo non valido (`Not an email address`); un nome utente sconosciuto (`User '<username>' not found`). Il nome utente dell'account stesso non è un ostacolo: può diventare il suo indirizzo.

---

## 🗝️ Restituire un'istanza gestita al suo proprietario {: #reassign-owner }

```bash
pipenv run ./dev.py user reassign-owner <username>
```

Per un'istanza `managed` il cui indirizzo del proprietario è stato confermato per errore, o di cui qualcuno si è impossessato: l'account `<username>` diventa il proprietario, con l'indirizzo di `LIBREFOLIO_ADMIN_EMAIL`. È lo stesso trattamento che un ripristino riserva all'account del proprietario.

- 👑 L'account assume l'indirizzo di `LIBREFOLIO_ADMIN_EMAIL`, diventa un amministratore attivo e l'unico proprietario: il contrassegno di proprietario di qualsiasi altro account viene rimosso.
- 🔑 La sua password smette di funzionare e le sue sessioni terminano; ogni link dell'account viene annullato, compresi i [link di reimpostazione](#reset-link).
- 📧 Un link di reimpostazione password viene inviato per email a quell'indirizzo: il proprietario lo apre e sceglie una password. Il comando non stampa mai il link. Se l'email non può partire, il link si trova solo nell'avviso *Password-reset link for the instance owner* che il comando scrive nel suo terminale; passalo al proprietario, oppure stampane un altro con [`user reset-link`](#reset-link).
- ❌ Il comando viene rifiutato, con uscita `1` e senza cambiare nulla: un'istanza che non è `managed` (`This instance is not managed (LIBREFOLIO_PROFILE): the command is for managed instances only`); `LIBREFOLIO_ADMIN_EMAIL` non impostata (`LIBREFOLIO_ADMIN_EMAIL is not set: it holds the address the owner must have`); un nome utente sconosciuto (`User '<username>' not found`); un altro account che ha già quell'indirizzo, o lo ha come nome utente (`Another account already has the address of LIBREFOLIO_ADMIN_EMAIL, or has it as its username: free it first with user set-email`): liberalo prima con [`user set-email`](#set-email).

---

## 👑 Concedere o revocare i diritti di amministratore {: #grant-or-remove-administrator-rights }

```bash
pipenv run ./dev.py user promote <username>
pipenv run ./dev.py user demote <username>
```

Una retrocessione disconnette l'account da ogni dispositivo.

- 👑 `demote` rifiuta l'ultimo amministratore attivo: `User '<username>' is the last active administrator: promote another user first`, uscita `1`.
- 🏁 `demote` rifiuta anche l'[amministratore iniziale](../configuration_accounts/initial_admin.md#initial-admin) ancora in attesa del suo link di configurazione, che fino a quel momento mantiene il suo ruolo: `User '<username>' is the initial administrator waiting for its setup: it keeps its role until then; deactivate it to cancel its setup link, or delete it from Settings › Administration › Users`, uscita `1`, senza cambiare nulla. Per annullare il suo link: `user deactivate` ([sopra](#reset-a-password-or-lock-an-account)). Per rimuovere l'account: eliminalo in [Utenti e inviti](delete.md#delete), senza prima revocare il ruolo. La riga di comando non elimina nessun account.

---

## 🧭 Riavviare le guide di un utente {: #reset-onboarding }

```bash
# Ogni guida, compresa la configurazione iniziale
pipenv run ./dev.py user reset-onboarding <username>

# Una sola guida
pipenv run ./dev.py user reset-onboarding <username> --flow intro_tour
```

La prossima volta che l'utente apre LibreFolio, la configurazione iniziale e le guide ricominciano, come alla sua prima visita; i dati e le preferenze dell'utente restano. `--flow` riavvia una sola guida: `pipenv run ./dev.py user reset-onboarding --help` elenca i nomi (`welcome`, `intro_tour`, `import_guide`…).
