# 🩺 Controlli all'avvio {: #startup-checks }

Subito dopo la riga `Starting LibreFolio`, il server controlla la propria configurazione senza modificare nulla.

**Dove li leggi:**

| Dove | Come |
| --- | --- |
| Il log del server | Una riga per riscontro, al livello corrispondente, con il nome del controllo in `check` (es. `platform.jwt_secret`). |
| **Impostazioni › Amministrazione › Sicurezza** (solo amministratori) | Gli stessi controlli, nella lingua dell'app; un numero sulla scheda conta errori e avvisi. Dopo aver corretto e riavviato, fai clic su **Controlla di nuovo** ([Sicurezza](../settings/security_tab.md#security-tab)). |

<div class="screenshot-container" style="max-width: 800px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="security" alt="La scheda Sicurezza: i riscontri dei controlli, i più gravi per primi, ciascuno con il suo link alla Guida, poi l'elenco ripiegato dei controlli superati"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Dove li risolvi:** salvo dove la tabella dice altro, nel **file `.env`** di LibreFolio.
Poi riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`.

| Livello | Il log dice (`check`) | Dove | Cosa fare |
| --- | --- | --- | --- |
| ℹ️ `info` | `The session key is random: every restart signs everyone out. To stay signed in, set JWT_SECRET.` | `.env` | Nulla, se disconnettere tutti a ogni riavvio va bene. Altrimenti imposta `JWT_SECRET`: [Mantieni gli utenti connessi](../index.md#session-persistence). |
| ⚠️ `warning` | `The session signing key from JWT_SECRET is … characters long: use at least 32 random characters` (o `from JWT_SECRET_FILE (<path>)`) | `.env`, o il file che la riga nomina | Genera una chiave di almeno 32 caratteri casuali, come in [Mantieni gli utenti connessi](../index.md#session-persistence), e mettila dove indica la riga. |
| ⚠️ `warning` | `Set both directly and through a *_FILE variable: …` | `.env` | Per ogni secret elencato, tieni solo una delle due: la variabile stessa ha la precedenza, il file viene ignorato. |
| ❌ `error` | `The instance key cannot be used: …`, che termina con `cannot be reached (Permission denied)` o `cannot be read (…)` | Riga di comando, sul server: la cartella `secrets/` e `instance.key` | Appartengono a un altro utente, o i permessi impediscono a LibreFolio di accedervi. Restituisci la proprietà di entrambi all'utente che esegue LibreFolio (`chown`), poi `chmod 700` sulla cartella e `chmod 600` sul file. Non sostituire mai la chiave con una nuova. Il server si avvia comunque. |
| ❌ `error` | `The instance key cannot be used: …`, con un altro motivo, come `is empty or blank` | Il file `secrets/instance.key` | È danneggiata: ripristinala da un backup, non sostituirla mai con una chiave nuova. Il server si avvia comunque. |
| ⚠️ `warning` | `… is open to other users (…): the folder should be 0700 and the file 0600` | Riga di comando, sul server | `chmod 700` sulla cartella `secrets/`, `chmod 600` su `instance.key`. |
| ⚠️ `warning` | `SESSION_COOKIE_SECURE=never: the session cookie is sent over plain HTTP too; prefer auto` | `.env` | Torna a `auto`, a meno che tu non abbia davvero bisogno di `never`: [`SESSION_COOKIE_SECURE`](../configuration/sessions.md#session-cookie-secure). |
| ⚠️ `warning` | `Requests come through a reverse proxy that LibreFolio does not trust: the limits per client address skip them. …` (`platform.client_address`; questo arriva dopo, alla prima richiesta di questo tipo, con i nomi degli header) | `.env` | Elenca il proxy in `FORWARDED_ALLOW_IPS`, o indica il suo header in `LIBREFOLIO_CLIENT_IP_HEADER`: [Quando LibreFolio non si fida del tuo proxy](../connection_proxy/untrusted_proxy.md#untrusted-proxy). |
| ℹ️ `info` | `Forwarding headers from a public address were ignored: …` (`platform.client_address`; anche alla prima richiesta di questo tipo) | `.env` | Nulla, a meno che un proxy su un indirizzo pubblico inoltri le richieste: in quel caso elencalo in `FORWARDED_ALLOW_IPS` ([L'indirizzo del visitatore](../connection_proxy/visitor_address.md#client-address)). |
| ℹ️ `info` | `LIBREFOLIO_FRAME_PROTECTION is off: any site can show LibreFolio in a frame` (`platform.frame_protection`) | `.env` | Rimuovi la variabile, ed elenca invece le pagine che possono mostrare LibreFolio in un frame: [Protezione dei frame](frame_protection.md#frame-protection). |
| ⚠️ `warning` | `LIBREFOLIO_FRAME_PROTECTION is off: LIBREFOLIO_FRAME_ANCESTORS has no effect, and any site can show LibreFolio in a frame` (`platform.frame_protection`) | `.env` | Rimuovi `LIBREFOLIO_FRAME_PROTECTION=false`, così che solo il tuo elenco possa mostrarlo in un frame: [Disattivare la protezione](frame_protection.md#frame-protection-off). |
| ℹ️ `info` | `The log level is DEBUG: the log records operational detail; …` (o `TRACE`) | `.env` | Torna a `INFO` quando hai finito di risolvere i problemi. |
| ❌ `error` | `LIBREFOLIO_TEST_MODE is on outside a test lane: test-only providers are served, the data are kept in the test data directory <path> and .env is not read; unset it on a production instance` (`platform.test_mode`) | L'ambiente del server, non `.env`: cerca da dove proviene, per esempio da un'unità di servizio | Rimuovi `LIBREFOLIO_TEST_MODE`, oppure impostala a `0`, poi riavvia. La modalità test serve ai test di LibreFolio stesso (`./dev.py test`, `./dev.py server --test`), che la attivano e disattivano da soli. Fino ad allora il server lavora sulla cartella che la riga nomina, non sulla tua [cartella dei dati](../filesystem.md): ciò che inserisci nel frattempo viene salvato lì. |
| ❌ `error` | `LIBREFOLIO_BACKUP_MAX_UPLOAD_MB cannot be used: expected a whole number of megabytes, 0 for no limit; restore uploads answer 503 until it is fixed` (`backup.upload_limit`) | `.env` | Un numero intero di megabyte, `0` per nessun limite, oppure rimuovi la variabile ([Il limite di upload di un ripristino](../backup_restore/restore_limits.md#restore-upload-limit)). Fino ad allora Impostazioni › Amministrazione › Backup non può caricare un archivio da ripristinare; la riga di comando ne ripristina comunque uno. Il server si avvia comunque. |
| ❌ `error` | `LIBREFOLIO_BACKUP_MAX_RESTORE_MB cannot be used: expected a whole number of megabytes, 0 for no limit; restore checks answer 503 until it is fixed` (`backup.restore_limit`) | `.env` | Come sopra, nella variabile che la riga nomina. Fino ad allora ogni controllo di un ripristino è rifiutato con `backup_restore_unavailable`, da Impostazioni › Amministrazione › Backup e dalla riga di comando, dove `LIBREFOLIO_BACKUP_MAX_RESTORE_MB=0` davanti a `backup restore` rimuove il limite per quel comando. Il server si avvia comunque. |
| ❌ `error` | `LIBREFOLIO_BACKUP_RECIPIENTS: item 2 is not an age recipient: …; the hosting panel's backups answer 503 until it is fixed` (o `expected at most 2 recipients`, `repeats an earlier recipient`) (`backup.recipients`) | `.env` | Una o due chiavi pubbliche `age1…`, separate da virgole, come le fornisce `backup keygen` ([Backup sigillati](../backup_sealed.md#sealed)). Il server si avvia comunque. |
| ⚠️ `warning` | `LIBREFOLIO_LOGIN_LIMIT=off: failed sign-ins are not limited; turn it back on unless this is a test instance` (`accounts.login_limit`) | `.env` | Nulla, su un'istanza destinata ai test. Altrimenti rimuovi la variabile, oppure impostala a `on`: [Accessi falliti](../configuration_accounts/login_limit.md#login-limit). |
| ❌ `error` | `LIBREFOLIO_SMTP_… cannot be used (SMTP_…): email stays off until it is fixed` (`email.smtp`) | `.env`, la variabile che la riga nomina | È disattivata solo l'email, nient'altro. Cosa significa ogni codice: [Problemi di configurazione](../email_troubleshooting/configuration.md#configuration-problems). Il server si avvia comunque. |
| ⚠️ `warning` | `LIBREFOLIO_SMTP_TLS=none with …: emails, their links and the SMTP password travel unencrypted; use starttls or tls` | `.env` | `LIBREFOLIO_SMTP_TLS=starttls` o `tls`, oppure invia tramite un relay sulla tua rete: [Note di sicurezza](../email_troubleshooting/security.md#security). |
| ℹ️ `info` | `LIBREFOLIO_PUBLIC_URL is not set: emails work, but none with a link (forgotten password, invitation, reset) can go out` (`email.links`) | `.env` | Nulla, se nessun link deve uscire via email. Altrimenti imposta `LIBREFOLIO_PUBLIC_URL` sull'indirizzo a cui i tuoi utenti aprono LibreFolio ([Account e registrazioni](../configuration_accounts/sign_ups.md#accounts), [Email](../email/index.md)). |
| ⚠️ `warning` | `LIBREFOLIO_PUBLIC_URL cannot start a link (it needs http:// or https:// and a host, with no user name, password, ? or #): no email with a link (forgotten password, invitation, reset) can go out` (`email.links`) | `.env` | Scrivi l'indirizzo con `http://` o `https://` e un nome host, senza nome utente, password, `?` o `#`, come `https://librefolio.example.com` ([Email](../email/index.md)). |
| ❌ `error` | `Stored plugin secrets that the instance key cannot read: <N>. Enter them again in the plugin settings, or restore the instance key they were saved with` (`platform.plugin_secrets`; compare più avanti, dopo che il database è pronto) | `secrets/instance.key` o `LIBREFOLIO_INSTANCE_KEY`; solo in ultima istanza **Impostazioni › Plugin** | La chiave dell'istanza è cambiata dopo il salvataggio di questi [secret dei plugin](../configuration_secrets/plugin_settings.md#plugin-secrets): procedura sotto. Il server si avvia comunque. |

??? note "🔑 Secret dei plugin illeggibili: rimettere la vecchia chiave"

    Cause: una `secrets/instance.key` persa che LibreFolio ha sostituito con una nuova, dati ripristinati senza la
    relativa `secrets/`, o un'altra `LIBREFOLIO_INSTANCE_KEY`.

    Se il log dice anche `The instance key cannot be used: …`, correggi prima quello (tabella sopra).

    1. **Hai ancora la vecchia chiave?** La tua copia di `secrets/instance.key`, salvata insieme alla cartella dei
       dati come dice [La chiave dell'istanza](../configuration_secrets/instance_key.md#instance-key), oppure il vecchio valore della
       variabile. Un archivio in chiaro creato con **Esegui il backup dell'istanza** lascia fuori la chiave; uno
       [sicuro](../backup_restore/secure.md#secure) porta con sé la chiave generata da LibreFolio e il suo ripristino ricifra
       questi secret.
    2. **Ferma LibreFolio**, metti la vecchia chiave al posto della nuova, avvia di nuovo.
       I secret tornano leggibili.

    !!! warning "⚠️ Prima che qualcuno inserisca di nuovo un secret"

        Un secret inserito di nuovo viene salvato sotto la nuova chiave e diventa illeggibile quando la vecchia
        torna in uso.

    Solo se la vecchia chiave è andata persa: inserisci di nuovo i secret in **Impostazioni › Plugin**. Da quel
    momento, la chiave da salvare è quella nuova.

    I secret personali non sono conteggiati: ogni utente vede i propri nella propria scheda.

**Errori che bloccano l'avvio.** Il server non parte, e l'errore è nell'output della console (con Docker,
`docker compose logs librefolio`): nomina la variabile e, quando esiste, il file, mai il secret. Correggi, poi avvia
di nuovo.

| Causa | Dove |
| --- | --- |
| Un `JWT_SECRET_FILE` o un `LIBREFOLIO_INSTANCE_KEY_FILE` che non riesce a fornire il proprio secret | Il file che la variabile indica ([Secret nei file](../configuration_secrets/secrets.md#secret-files)) |
| Una chiave dell'istanza fornita da te più corta di 32 caratteri | `.env`, `LIBREFOLIO_INSTANCE_KEY` |
| Un `LIBREFOLIO_LOGIN_LIMIT` diverso da `on` o `off` | `.env` ([Accessi falliti](../configuration_accounts/login_limit.md#login-limit)) |
| Una variabile `LIBREFOLIO_OIDC_…` che non si può usare, oppure `LIBREFOLIO_OIDC_ISSUER` senza `LIBREFOLIO_OIDC_CLIENT_ID` o senza un `LIBREFOLIO_PUBLIC_URL` utilizzabile | `.env` ([SSO: le variabili](../configuration_accounts/sso.md#variables)) |
| Un `LIBREFOLIO_PASSWORD_LOGIN` diverso da `on`, `admins` o `off`; `admins` o `off` senza un provider di accesso; `off` su un'istanza gestita | `.env` ([`LIBREFOLIO_PASSWORD_LOGIN`](../configuration_accounts/password_login.md#librefolio-password-login)) |
| Una cartella di lavoro o di cache che è un link, appartiene a un altro utente, può essere letta da altri, si trova dentro la directory dei dati o non è un percorso assoluto | `.env`, `LIBREFOLIO_WORK_DIR` o `LIBREFOLIO_CACHE_DIR` ([Server, dati e log](../configuration/server.md#librefolio-work-dir)) |
