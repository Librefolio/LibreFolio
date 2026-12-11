# 📧 Email

LibreFolio invia email tramite un server SMTP che indichi in alcune variabili d'ambiente.
L'email è **facoltativa**: senza di essa non cambia nulla, non viene inviato nulla e i link di invito e di
reimpostazione della password vengono copiati a mano.

Cosa invia LibreFolio:

- **Un'email di prova**, che un amministratore invia al proprio indirizzo da
  **Impostazioni › Amministrazione › Email**.
- **I link di invito e di reimpostazione della password creati da un amministratore**, con **Invia via email** nei
  rispettivi dialoghi: [Link inviati da un amministratore](../email_flows/admin_links.md#admin-links).
- **Un link di reimpostazione per una password dimenticata**, a chi ne richiede uno dalla pagina di accesso:
  [Password dimenticate](../email_flows/forgot_password.md#forgot-password).
- **Il link di configurazione dell'amministratore iniziale**, una volta, quando LibreFolio crea quell'amministratore
  da `LIBREFOLIO_ADMIN_EMAIL` e genera il link da solo: [L'amministratore iniziale](../configuration_accounts/initial_admin.md#initial-admin).
- **Un link per confermare l'indirizzo email di un nuovo account**, quando **Richiedi verifica email** è
  attivo: [Verifica dell'email](../email_flows/verification.md#verification).
- **Un avviso al vecchio indirizzo e una conferma al nuovo** quando qualcuno cambia l'indirizzo email del proprio account:
  [Cambi di indirizzo email](../email_flows/email_change.md#email-change-notice).

Le email con un link richiedono anche `LIBREFOLIO_PUBLIC_URL`: [Email con un link](../email_flows/public_url.md#public-url).

Per configurare l'email:

1. **Nel `.env` di LibreFolio**, sezione `# Email`: scrivi le variabili `LIBREFOLIO_SMTP_*`, almeno il server e il
   mittente, più il login quando il server lo richiede. Copia l'[esempio](examples.md#examples) del tuo caso.
2. **Nello stesso `.env`**, per le email con un link: `LIBREFOLIO_PUBLIC_URL` ([Email con un link](../email_flows/public_url.md#public-url)).
3. **Da terminale**: riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`.
4. **In LibreFolio**, **Impostazioni › Amministrazione › Email**: lo stato indica **Pronto**. Invia a te stesso
   un'[email di prova](email_tab.md#test-email).

!!! info "📚 Questa guida è divisa in più pagine"

    Questa pagina configura l'email: dove vive la configurazione e le sue variabili. Il resto della guida:

    - [Esempi per server](examples.md): un secret di Docker, un provider di posta, Gmail, un relay locale.
    - [La scheda Email](email_tab.md): lo stato, l'indirizzo nei link inviati per email e l'email di prova.
    - [Email: link e messaggi](../email_flows/index.md): le email con un link, le password dimenticate, i loro limiti, la verifica dell'email e l'avviso di un cambio di indirizzo.
    - [Email: quando non funziona](../email_troubleshooting/index.md): gli errori, cosa dice il log e le note di sicurezza della configurazione SMTP.

---

## 🔐 Dove si trova la configurazione {: #where-it-lives }

**Solo da variabili d'ambiente**, scritte nel `.env` come le altre [opzioni](../configuration/index.md): `./dev.py` e
Docker Compose (`env_file: .env`) le passano al server. La password anche in un file segreto.

- **Mai memorizzata.** Non è nel database e un backup di LibreFolio non la contiene: conserva una tua copia di
  `.env` e del file della password.
- **Mai mostrata.** Nessuna pagina dell'interfaccia mostra server, porta, utente, mittente o password.
  [Impostazioni › Amministrazione › Email](email_tab.md#email-tab) dice se l'email funziona e, se no, quale variabile
  correggere; dei valori `LIBREFOLIO_SMTP_*` mostra solo il limite orario.
- **Pubblico: solo se l'email è pronta.** `/api/v1/system/instance`, leggibile da chiunque raggiunga il server,
  dice `"available": true` quando lo stato è **Pronto** e `"links": true` quando, in più, le email possono
  portare un link ([Email con un link](../email_flows/public_url.md#public-url)). Nient'altro.
- **Riavvia dopo una modifica.** Con Docker Compose, esegui `docker compose up -d`.

Per disattivare l'email: **nel `.env`** rimuovi `LIBREFOLIO_SMTP_HOST` o lasciala vuota, poi riavvia. Le altre
variabili possono restare: senza un server, LibreFolio le ignora.

---

## 📋 Le variabili {: #variables }

**Nel `.env`**, sezione `# Email`. `.env.example` le elenca commentate: copia le righe che ti servono.

| Variabile | Predefinito | Valori accettati |
| --- | --- | --- |
| `LIBREFOLIO_SMTP_HOST` | _non impostato_: email disattivata | Il server SMTP: un nome host, come `smtp.example.com`, o un indirizzo IP, e nient'altro: niente `smtp://`, niente `user@`, niente `:587`, niente percorso. Un indirizzo IPv6 senza parentesi quadre, come `fd00::25`. |
| `LIBREFOLIO_SMTP_TLS` | `starttls` | `starttls`, `tls` o `none`, in maiuscolo o no: [Modalità di crittografia](#encryption-modes). |
| `LIBREFOLIO_SMTP_PORT` | `587` con `starttls`, `465` con `tls`, `25` con `none` | Un numero intero da 1 a 65535. Impostala solo se il server usa una porta diversa da quella della sua modalità. |
| `LIBREFOLIO_SMTP_USER` | _non impostato_: nessun login | Il login del tuo account sul server SMTP. |
| `LIBREFOLIO_SMTP_PASSWORD` | _non impostato_ | La password di quel login, usata esattamente come scritta, spazi inclusi. Oppure `LIBREFOLIO_SMTP_PASSWORD_FILE`: il percorso di un file che la contiene. |
| `LIBREFOLIO_SMTP_FROM` | _obbligatorio_ con un server | Il mittente: un indirizzo, con o senza nome, come `LibreFolio <noreply@example.com>` o `noreply@example.com`. |
| `LIBREFOLIO_SMTP_REPLY_TO` | _non impostato_: le risposte vanno al mittente | L'indirizzo a cui vanno le risposte. |
| `LIBREFOLIO_SMTP_MAX_PER_HOUR` | `50` | Quante email LibreFolio può inviare in un'ora, per processo del server: un numero intero, almeno 1. |
| `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` | `20` | Quante email di registrazione può attivare un indirizzo client in un'ora, per processo del server: un numero intero, almeno 1. Oltre il limite, i nuovi account vengono creati e restano in attesa, ma le loro email vengono trattenute: [Limiti delle email di verifica](../email_flows/verification_limits.md#verification-limits). Non è una variabile SMTP (il nome non inizia con `LIBREFOLIO_SMTP_`), ma viene controllata con loro e letta solo quando un server è impostato. |

- **Vuoto equivale a non impostato**: un valore vuoto, o di soli spazi, conta come non impostato.
- **Il login va in coppia**: `LIBREFOLIO_SMTP_USER` insieme a una password, o nessuno dei due per un server che
  accetta posta senza login.
- **La password in un file**: `LIBREFOLIO_SMTP_PASSWORD_FILE` segue [Segreti nei file](../configuration_secrets/secrets.md#secret-files).
  La password è il testo del file così com'è, qualunque carattere contenga, senza le interruzioni di riga alla
  fine. Imposta una sola delle due: se sono impostate entrambe, vince `LIBREFOLIO_SMTP_PASSWORD`, il file viene
  ignorato e il log di avvio contiene un avviso. A differenza di `JWT_SECRET_FILE`, un file della password che
  non può essere letto non blocca il server: l'email resta disattivata finché non viene corretto.
- **I limiti orari contano per processo del server**, sugli ultimi 60 minuti, in memoria:
  `LIBREFOLIO_SMTP_MAX_PER_HOUR` e `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` allo stesso modo. Un riavvio
  riparte da zero. `./dev.py server --workers 4` esegue quattro processi, ciascuno con il proprio conteggio:
  l'istanza può inviare fino a quattro volte il limite ([Avviare il server](../cli_tools/server.md#start-the-server)).
  L'immagine Docker esegue un solo processo.

### 🔑 Modalità di crittografia {: #encryption-modes }

| `LIBREFOLIO_SMTP_TLS` | Cosa fa | Porta usuale |
| --- | --- | --- |
| `starttls` (predefinito) | Si connette, poi passa alla crittografia prima di inviare qualsiasi cosa. Un server che non lo offre viene rifiutato: nulla esce in chiaro. | 587 |
| `tls` | Crittografato dal primo byte, detto anche SSL/TLS o SMTPS. | 465 |
| `none` | Nessuna crittografia: messaggi, link e password viaggiano in chiaro. Solo per un relay sulla stessa macchina o sulla tua rete locale. | 25 |

- Con `starttls` e `tls`, LibreFolio controlla il certificato del server: deve essere valido ed emesso per il
  nome in `LIBREFOLIO_SMTP_HOST`. Scrivi il nome per cui è emesso il certificato, di solito non l'indirizzo IP.
- La porta segue la modalità, non il contrario: `LIBREFOLIO_SMTP_PORT=465` da sola mantiene `starttls`, che un
  server sulla porta 465 non si aspetta. Per la porta 465, imposta `LIBREFOLIO_SMTP_TLS=tls`.

---

## 🔗 Voci correlate {: #related }

- 📄 **[Email: link e messaggi](../email_flows/index.md)** — Email con un link, Link inviati da un amministratore, Password dimenticate, …
- 📄 **[Email: quando non funziona](../email_troubleshooting/index.md)** — Quando non funziona, Note di sicurezza
- 📝 **[Configurazione](../configuration/index.md)** — Il file `.env` e le sue opzioni principali, e
  `LIBREFOLIO_PUBLIC_URL`
- 🔐 **[Configurazione: segreti e impostazioni dei plugin](../configuration_secrets/index.md)** — Segreti nei file,
  come la password SMTP
- 🩺 **[Configurazione: controlli e protezioni](../configuration_security/index.md)** — I controlli all'avvio
- ⚙️ **[Impostazioni globali](../settings/index.md)** — L'interruttore **Richiedi verifica email**
- 👥 **[Utenti e inviti](../users/index.md)** — Account in attesa e come consentirne l'accesso a uno
- 🛠️ **[Strumenti da riga di comando](../cli_tools/index.md)** — Link di invito e di reimpostazione della password dalla riga
  di comando
- 🐳 **[Docker avanzato](../docker_advanced/index.md)** — Il file Compose e l'utente che esegue LibreFolio
  nel container
- 📂 **[Struttura del filesystem](../filesystem.md)** — Dove viene conservato il log
- 👤 **[Profilo](../../user/settings/profile/index.md)** — L'indirizzo email del tuo account
- 🧑‍💻 Per gli sviluppatori: **[Servizio email (SMTP)](../../developer/backend/email/index.md)** — Come funziona
  il servizio al suo interno
