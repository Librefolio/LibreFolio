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

    Questa pagina configura l'email: dove vive la configurazione. Il resto della guida:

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

Ogni variabile, il suo valore predefinito e i valori che accetta: [Configurazione › Email](../configuration/email.md#email-variables).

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
