# 🗝️ Password dimenticate {: #forgot-password }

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
- **Un account che qui non può usare una password** non riceve un link: se è collegato al [provider di accesso](../configuration_accounts/sso.md#sso), l'email dice di entrare da lì; senza password e senza collegamento, di chiedere a un amministratore. Un account con la password [chiusa](../configuration_accounts/password_login.md#password-login) e non collegato non riceve nulla.

È sicuro perché cambiare l'indirizzo email di un account richiede la password attuale ([Profilo](../../user/settings/profile/email-change.md)): vedi [Note di sicurezza](../email_troubleshooting/security.md#security).

**La pagina di accesso:**

| Stato dell'istanza | Cosa mostra la pagina |
| --- | --- |
| La password [riservata o spenta](../configuration_accounts/password_login.md#password-login) | **Non riesci a entrare?** al posto di **Password dimenticata?**: a chi chiedere, senza modulo. |
| Email **Pronta** e un `LIBREFOLIO_PUBLIC_URL` utilizzabile | **Password dimenticata?** apre il modulo per farlo, senza i comandi del server (restano in [Strumenti a riga di comando](../users/command_line/reset_lock.md#reset-a-password-or-lock-an-account)). Cosa dice il modulo: sotto la tabella. |
| Altrimenti, sulla tua installazione | Quel comando, aperto, sotto l'avviso: *Il recupero via email non è disponibile su questa istanza. Reimposta la password dal terminale del server, o chiedi al tuo amministratore un link di reimpostazione della password.* |
| Altrimenti, su un'istanza gestita, o quando la pagina non riesce a leggere la configurazione dell'istanza dal server | Solo il consiglio: *Chiedi al tuo amministratore un link di reimpostazione della password: può crearne uno per il tuo account.* |

Quando il modulo c'è:

- dopo una richiesta dice *Email inviata: controlla anche la cartella spam.*, lo stesso per tutti;
- il suo pulsante fa il conto alla rovescia di 5 minuti, l'intervallo per un account, prima della richiesta successiva; ricaricare la pagina mantiene
  il conto alla rovescia;
- su un'istanza gestita, sotto il modulo compare anche il consiglio dell'ultima riga.

Un amministratore crea quel link in **Impostazioni › Amministrazione › Utenti**, anche senza email ([Link di reimpostazione password](../users/reset_links.md#reset-links)).

**I limiti:**

| Limite | Superato |
| --- | --- |
| `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` richieste all'ora (20 per impostazione predefinita) dallo stesso indirizzo. Un conteggio condiviso con le registrazioni e con **Invia di nuovo il link** ([Limiti sulle email di attivazione e reimpostazione password](activation_limits.md#activation-limits)). Un indirizzo IPv6 conta per il suo /64, il blocco che un abbonato di solito detiene. | Rifiutate finché non si libera un posto in quel conteggio, o nel limite orario dell'istanza se quello attende più a lungo. La risposta dice quanto tempo. |
| 3 richieste all'ora per lo stesso nome utente o indirizzo email, che un account corrisponda o no | Rifiutate finché la più vecchia di esse non ha un'ora. |
| Il limite orario dell'istanza, `LIBREFOLIO_SMTP_MAX_PER_HOUR` | Rifiutata finché un'email non rientra di nuovo. |
| 3 email all'ora alla stessa casella, qualunque account riguardino e comunque sia scritto il suo indirizzo | Nulla viene inviato; la risposta resta la stessa. |
| 1 email ogni 5 minuti, e 3 all'ora, per lo stesso account, compresi i link creati da un amministratore | Nulla viene inviato; la risposta resta la stessa. Due richieste nello stesso momento non possono essere entrambe inviate. |

Dove risiedono i conteggi:

- il limite per account conta i link di reimpostazione dell'account nel database;
- gli altri sono in [un piccolo file a sé](../filesystem.md#attempt-limits): un solo conteggio per l'intera istanza, che un riavvio non azzera;
- un'email di reimpostazione che non è partita conta comunque, per l'account e per la casella.

**Una casella, comunque sia scritto il suo indirizzo.** Il limite per casella conta gli alias di un indirizzo come una sola casella:

| Grafia | Casella conteggiata |
| --- | --- |
| Maiuscole | Non contano. |
| `name+news@example.com` | `name@example.com`: un `+tag` non conta, su qualsiasi dominio. |
| `first.last@googlemail.com` | `firstlast@gmail.com`: i punti di un indirizzo Gmail non contano, e `googlemail.com` è `gmail.com`. |

- I limiti delle [email di verifica](verification_limits.md#verification-limits) e degli [avvisi di cambio email](email_change.md#email-change-notice) contano allo stesso modo.
- Ogni email viene comunque inviata all'indirizzo esattamente come è registrato nell'account.
- Una casella che accetta posta sotto qualsiasi nome, come un dominio catch-all o `anything@user.fastmail.com` di Fastmail, conta ogni nome separatamente: solo il limite orario dell'istanza li trattiene.

**Dietro un reverse proxy**, l'indirizzo che conta è quello del visitatore, come lo legge LibreFolio ([L'indirizzo del visitatore](../connection_proxy/visitor_address.md#client-address)):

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

- **Un proxy non fidato su un indirizzo locale**, come un container proxy davanti all'immagine Docker, la configurazione abituale: un visitatore non può esaurire per tutti il conteggio di **Password dimenticata?**, di **Invia di nuovo il link** e delle registrazioni.

    I limiti per nome utente o indirizzo email, per account e per casella, e il limite orario dell'istanza, contano comunque.

    Il log avverte una volta per processo del server, e i controlli di sicurezza lo segnalano come un avviso di `platform.client_address` ([L'indirizzo del visitatore](../connection_proxy/visitor_address.md#client-address)).
- **Un proxy non fidato su un indirizzo pubblico**, come un CDN: le prime `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` richieste di chiunque esauriscono il conteggio attraverso il proxy per tutti, fino a un'ora. Segnala il proxy a LibreFolio.
