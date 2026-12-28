# 🛡️ La Content-Security-Policy {: #csp }

Dice al browser cosa può eseguire una pagina e a cosa può connettersi. LibreFolio ne **applica sempre** una, in ogni
profilo, senza impostazione per disattivarla.

Nel caso usuale non ti chiede nulla: conta solo quando qualcosa tra
LibreFolio e il browser aggiunge uno script alla pagina ([Uno script che non hai inviato](#csp-blocked-script)).

| Cosa | Policy | Effetto |
|---|---|---|
| Ogni pagina di LibreFolio: la web app, la documentazione (`/mkdocs`) e, dove sono attive, le pagine proprie dell'API a `/api/v1/docs` e `/api/v1/redoc` | `object-src 'none'; base-uri 'self'; form-action 'self'` | Nessun contenuto plugin (`<object>`, `<embed>`), nessun `<base>` e nessun form verso un altro sito: LibreFolio non ne usa nessuno. Un PDF non è una pagina: non ne contiene nessuna. |
| Le pagine della web app | `script-src`: solo gli script di LibreFolio stesso; i suoi script inline sono consentiti dal loro hash, calcolato dai file della web app | Uno script scritto nella pagina da chiunque altro non viene eseguito. |
| Le pagine della web app | `worker-src 'self' blob:` | I worker del visualizzatore PDF. |
| Le pagine proprie dell'API a `/api/v1/docs` e `/api/v1/redoc`, solo dove `LIBREFOLIO_API_DOCS` è attivo | `script-src 'self' https://cdn.jsdelivr.net`, `worker-src 'self' blob:`, `connect-src 'self'` | Pagine proprie di LibreFolio, non di FastAPI: Swagger UI e ReDoc da `cdn.jsdelivr.net` a una versione fissa, con checksum verificato dal browser (Subresource Integrity). Script di avvio dalla tua istanza: nessuno script inline, nessun Google Fonts. Il worker è la ricerca di ReDoc. Con le pagine disattivate, nulla di tutto questo esiste. |
| Gli script della build della web app, i file sotto `/_app/` | `script-src 'self'`, lo stesso `connect-src` delle pagine, `worker-src 'self' blob:`, `object-src 'none'`, `base-uri 'self'` | Vale solo se un browser esegue uno di questi file come **worker**: carica gli script di LibreFolio e nient'altro, si connette solo dove possono le pagine. Oggi l'unico worker avviato da un file è quello che elabora i prezzi; quello del visualizzatore PDF parte da un `blob:` e mantiene la policy della pagina. |
| Le pagine della web app | `connect-src 'self'`, e l'origine di [`LIBREFOLIO_PUBLIC_URL`](../configuration_accounts/sign_ups.md#accounts) quando è impostata | Dove la pagina può inviare richieste: solo alla tua istanza. |
| Ogni risposta, con la [Protezione dei frame](frame_protection.md#frame-protection) attiva (l'impostazione predefinita) | `frame-ancestors 'self'`, poi gli indirizzi di `LIBREFOLIO_FRAME_ANCESTORS` | Solo le pagine di LibreFolio stesso, e quelle che elenchi, possono mostrarla in un frame. |

**Non** applica `default-src`, `style-src`, `img-src`, `font-src` e `frame-src`: immagini, stili, font e frame
restano liberi. Le icone e gli avatar che stanno su altri siti arrivano al browser attraverso la tua istanza;
[Cosa contatta il browser di chi guarda](../privacy_for_hosts.md#browser-requests) elenca le eccezioni. Se un'altra
pagina può mostrare LibreFolio in un frame lo decide solo la
[Protezione dei frame](frame_protection.md#frame-protection).

Quando ricostruisci la web app dai sorgenti mentre LibreFolio è in esecuzione, gli hash seguono la nuova build: non
devi riavviarlo.

??? note "📄 L'anteprima PDF non chiede nulla a terze parti"

    Il motore del visualizzatore è una copia propria di LibreFolio, e `connect-src` resta limitato all'indirizzo di
    LibreFolio stesso. Se quella copia non è raggiungibile, l'anteprima mostra il visualizzatore PDF del tuo browser.

    L'unica cosa che il visualizzatore scarica è il testo cinese, giapponese e coreano, e la chiede alla tua istanza
    (`/api/v1/files/pdf-fonts/…`, solo per utenti autenticati).

    La prima volta, **il server** scarica il font da
    `cdn.jsdelivr.net` (indirizzo e versione fissi), lo conserva solo se il suo checksum (sha256) corrisponde all'elenco
    fornito con LibreFolio, e lo memorizza in `pdf-fonts/` della [cartella della cache](../filesystem.md#cache), fuori dalla directory
    dei dati.

    - Puoi eliminare quella cartella: i font vengono scaricati di nuovo quando un PDF ne ha bisogno. Non fa parte di
      un backup.
    - Un'istanza che non raggiunge `cdn.jsdelivr.net` mostra quel PDF senza quei caratteri.
    - Un file che non corrisponde all'elenco viene scartato, e il log ha un avviso che lo nomina.

## 🕵️ Uno script che non hai inviato {: #csp-blocked-script }

Un proxy, un CDN o un'estensione del browser che **aggiunge uno script** alle pagine di LibreFolio viene bloccato,
come qualsiasi altra cosa che LibreFolio non ha inviato.

**Cosa vedi:**

- la pagina funziona, ma può perdere il pezzo che quello script forniva: un contatore, un indirizzo offuscato, un
  widget dell'estensione;
- la console del browser mostra, una volta per caricamento della pagina:

    ```text
    LibreFolio blocked a script it did not send (<source>): a proxy, a CDN or a browser extension adds it. Guide: https://<your address>/mkdocs/admin/configuration_security/#csp
    ```

    `<source>` è l'origine dell'indirizzo dello script (come `https://cdn.example.com`), `inline` per uno script scritto nella pagina, o `eval`;

- in **Impostazioni › Amministrazione › Sicurezza** ([Sicurezza](../settings/security_tab.md#security-tab)), il browser che l'ha
  incontrato mostra l'avviso *Questa scheda del browser ha bloccato uno script che LibreFolio non ha inviato (…)*, con le sorgenti. L'avviso appartiene a quella scheda del
  browser e sparisce quando la chiudi.

Non viene inviato nulla al tuo server: nessun report, nessuna richiesta. Console e scheda sono gli unici posti in cui
il browser lo segnala.

**Cosa fare:** disattiva l'aggiunta per l'indirizzo di LibreFolio. Nessuna impostazione amplia la policy.

| Chi aggiunge lo script | Dove si risolve | Cosa fare |
| --- | --- | --- |
| **Cloudflare**: Rocket Loader, Email Address Obfuscation, configurazione automatica di Web Analytics | La dashboard di Cloudflare, per il nome host di LibreFolio | Disattiva Rocket Loader (*Speed › Optimization*), Email Address Obfuscation (*Scrape Shield*) e la configurazione automatica di Web Analytics (*Analytics & Logs › Web Analytics*). Una *Configuration Rule* lo fa solo per quel host e lascia gli altri tuoi siti come sono. I nomi dei menu cambiano di tanto in tanto. |
| **Nginx**: un `sub_filter` che scrive uno `<script>` nelle pagine | La configurazione di Nginx, nel `server` o nel `location` che fa da proxy a LibreFolio | Rimuovi quel `sub_filter`. |
| **Un'estensione del browser** che aggiunge uno script proprio a ogni pagina | Il browser | Disattivala per l'indirizzo di LibreFolio, oppure prova la pagina in una finestra privata, che di solito funziona senza estensioni. |

Poi ricarica la pagina: la riga sparisce dalla console. L'avviso nella scheda Sicurezza resta finché non chiudi quella
scheda del browser.

## 🔗 Un indirizzo pubblico che non può essere usato {: #csp-public-url }

`LIBREFOLIO_PUBLIC_URL` aggiunge la sua origine (`scheme://host`, con la porta solo quando non è quella predefinita) a
`connect-src`. Un valore che non può essere usato (senza `http://` o `https://`, o con nome utente o password) non
aggiunge nulla: il server si avvia e serve come al solito, e il log ha l'avviso *LIBREFOLIO_PUBLIC_URL cannot be used*.

Correggi il valore in **`.env`** ([Account e registrazioni](../configuration_accounts/sign_ups.md#accounts)).
Riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`.

## 📡 Il controllo dell'indirizzo di un link di condivisione {: #csp-address-check }

Il campo **Indirizzo del server** nei dialoghi di invito e reimpostazione della password della scheda
[Utenti](../users/share_link.md#server-address) non chiede dati all'indirizzo: la policy lo impedirebbe.

Carica una piccola immagine
trasparente dall'indirizzo digitato, `/api/v1/auth/address-probe.png`, consentita dalla policy, e ne legge la
dimensione: una dimensione dice che **questa** istanza risponde lì, un'altra che risponde qualcos'altro.
