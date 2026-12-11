# 📤 Errori di invio {: #sending-errors }

L'email di prova, in **Impostazioni › Amministrazione › Email**, dice perché non è partita.
La risposta esatta del server è nel log ([Cosa dice il log](logs.md#logs)).

Un'email attraversa questi passaggi, e il primo che va male dà il codice:

```mermaid
flowchart LR
    C["Connessione<br>CONNECTION_FAILED"] --> T["Crittografia<br>TLS_FAILED"]
    T --> A["Accesso<br>AUTH_FAILED"]
    A --> S["Mittente<br>SENDER_REFUSED"]
    S --> R["Destinatario<br>RECIPIENT_REFUSED"]
    R --> M["Messaggio<br>SEND_FAILED"]
```

Quindi il codice dice anche fin dove è arrivato LibreFolio: con `TLS_FAILED` il server è stato raggiunto. `TIMEOUT` può arrivare a qualsiasi passaggio.

| Cosa vedi (email di prova) | Codice | Perché | Cosa fare — dove |
| --- | --- | --- | --- |
| LibreFolio non riesce a raggiungere il server SMTP… | `CONNECTION_FAILED` | Nome del server, porta o firewall. Il nome è risolto da dove gira LibreFolio: in un container, `localhost` è il container stesso | **`.env`**: `LIBREFOLIO_SMTP_HOST`, `LIBREFOLIO_SMTP_PORT`. **Rete**: un firewall che rifiuta la connessione. |
| La connessione sicura non è riuscita… | `TLS_FAILED` | Modalità e porta non vanno insieme; con `starttls` il server non offre la crittografia; certificato non valido o non rilasciato per il nome in `LIBREFOLIO_SMTP_HOST` (autofirmato, o un IP al posto del nome, fallisce) | **`.env`**: `starttls` con 587, `tls` con 465; in `LIBREFOLIO_SMTP_HOST` il nome del certificato. **Server SMTP**: un certificato valido. |
| Il server SMTP ha rifiutato il login… | `AUTH_FAILED` | Utente o password errati. Un server senza login rifiuta il login | **`.env`**: utente e password; con un provider, una password per l'app. Server senza login: rimuovi entrambi. |
| Il server SMTP ha rifiutato l'indirizzo del mittente… | `SENDER_REFUSED` | Il server accetta solo gli indirizzi con cui il tuo account può inviare. Senza un utente, può comunque richiedere un login | **`.env`**: in `LIBREFOLIO_SMTP_FROM` uno di quegli indirizzi, oppure aggiungi il login. |
| Il server SMTP ha rifiutato il tuo indirizzo. | `RECIPIENT_REFUSED` | L'email del tuo account. Senza un login, un server può rifiutarsi di inoltrare verso altri domini: la risposta nel log lo dice | **Interfaccia**: il tuo indirizzo in [Profilo](../../user/settings/profile/index.md). **Server SMTP**: il relay. |
| Il server SMTP non ha risposto in tempo. | `TIMEOUT` | Oltre i 20 secondi che LibreFolio attende per ogni passaggio: un firewall che scarta la connessione senza rifiutarla, oppure `starttls` sulla porta 465 | **`.env`**: la coppia modalità/porta. **Rete**: il firewall. |
| Il server SMTP non ha accettato il messaggio. | `SEND_FAILED` | Il server ha rifiutato il messaggio stesso. Le lettere non ASCII prima della `@`, come `zoë@example.com`, richiedono SMTPUTF8: senza, l'email non lascia mai LibreFolio e il log riporta `SMTPNotSupportedError` | **Log**: la risposta del server dice perché. **Server SMTP**: SMTPUTF8, o un indirizzo ASCII. |
| Il limite orario di … email è raggiunto… (stato), oppure Il limite orario delle email è raggiunto: riprova tra … min. (prova) | `EMAIL_RATE_LIMITED` | Massimo dell'ora raggiunto | Attendi i minuti mostrati. Per aumentare il limite, **`.env`**: alza `LIBREFOLIO_SMTP_MAX_PER_HOUR` e riavvia. |
| L'email è disattivata o non funzionante su questa istanza. | `EMAIL_UNAVAILABLE` | La configurazione è cambiata da quando hai caricato la scheda, per esempio dopo un riavvio | **Interfaccia**: ricarica la scheda: mostra lo stato e il suo problema. |
| L'indirizzo del tuo account non è un indirizzo email valido. | `EMAIL_RECIPIENT_INVALID` | L'email del tuo account | **Interfaccia**: correggilo in [Profilo](../../user/settings/profile/index.md). |
| Non è stato possibile inviare l'email di prova. | — | Nessuna risposta nota, per esempio un errore di rete | Ricarica la pagina e guarda il **log**. |
| Email di prova inviata al tuo indirizzo…, ma non arriva nulla | — | Il server ha accettato: da lì in poi, la consegna è compito suo. Un mittente su un dominio che non autorizza quel server può essere respinto o finire nello spam lungo il percorso | Cartella spam, poi i **log del server o del provider**. |

**Non è stato possibile leggere lo stato dell'email.**: la scheda non ha raggiunto il server. Ricarica; se persiste, guarda il log.

**Invia per email**, nelle finestre di invito e di reimpostazione, dice perché un collegamento non è partito:

| Cosa vedi (finestra) | Codice | Perché | Cosa fare — dove |
| --- | --- | --- | --- |
| L'email è disattivata o non funzionante su questa istanza. | `EMAIL_UNAVAILABLE` | La configurazione è cambiata da quando hai aperto la finestra, per esempio dopo un riavvio | **Interfaccia**: [Impostazioni › Amministrazione › Email](../email/email_tab.md#email-tab). |
| Le email non possono portare collegamenti: LIBREFOLIO_PUBLIC_URL non è impostata, o non può iniziare un collegamento. | `EMAIL_LINKS_UNAVAILABLE` | Manca l'inizio dei collegamenti | **`.env`**: imposta `LIBREFOLIO_PUBLIC_URL`, poi riavvia ([Email con un collegamento](../email_flows/public_url.md#public-url)). |
| Questo collegamento non funziona più: creane uno nuovo. | `EMAIL_LINK_INVALID` | Collegamento scaduto, usato o revocato | **Interfaccia**: crea un nuovo collegamento e invia quello. |
| L'account non è attivo: attivalo prima di inviargli un collegamento di reimpostazione. | `EMAIL_ACCOUNT_INACTIVE` | Account disattivato | **Interfaccia**: **Riattiva** in [Utenti e inviti](../users/accounts.md#actions); oppure **riga di comando**: `user activate` ([CLI](../cli_tools/index.md)). Poi invia di nuovo il collegamento. |
| Inserisci l'indirizzo a cui inviare l'invito. | `EMAIL_RECIPIENT_REQUIRED` | L'invito non contiene alcun indirizzo | **Interfaccia**: digitane uno in **Invia a**. |
| Questo non è un singolo indirizzo email valido. | `EMAIL_RECIPIENT_INVALID` | Indirizzo non valido. Per una reimpostazione, è quello dell'account stesso | **Interfaccia**: correggi **Invia a**. Per la reimpostazione, copia invece il collegamento. |
| Il limite orario delle email è raggiunto: riprova tra … min. | `EMAIL_RATE_LIMITED` | Massimo dell'ora raggiunto | Attendi i minuti mostrati. Per aumentare il limite, **`.env`**: alza `LIBREFOLIO_SMTP_MAX_PER_HOUR` e riavvia. |
| Il server SMTP ha rifiutato l'indirizzo del destinatario. | `RECIPIENT_REFUSED` | L'indirizzo del collegamento: **Invia a** per un invito, l'email dell'account per una reimpostazione. Senza un login, un server può rifiutarsi di inoltrare verso altri domini | **Interfaccia**: l'indirizzo. **Log**: la risposta del server. **Server SMTP**: il relay. |
| Gli altri messaggi dell'email di prova | `CONNECTION_FAILED`, `TLS_FAILED`, `AUTH_FAILED`, … | Come nella tabella sopra | Come nella tabella sopra. |
| Non è stato possibile inviare l'email. | — | Nessuna risposta nota, per esempio un errore di rete | Ricarica la pagina e guarda il **log**. |

`EMAIL_RECIPIENT_NOT_ALLOWED` (un altro indirizzo per un collegamento di reimpostazione) arriva solo dall'API: la finestra non lo restituisce mai.
