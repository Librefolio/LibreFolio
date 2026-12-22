# ✉️ Cambio dell'indirizzo email

## 📬 Cambi di email verificati {: #email-change-verified }

Con l'email funzionante **e** un `LIBREFOLIO_PUBLIC_URL` utilizzabile ([Email con un link](public_url.md#public-url)) — la stessa condizione che **Email** mostra come «link pronti» — un nuovo indirizzo digitato in [Profilo](../../user/settings/profile/email-change.md#email-change-verified) non cambia l'account. Il cambio attende un link inviato al nuovo indirizzo, e l'account mantiene il suo indirizzo e le sue sessioni finché non si fa clic sul link.

```mermaid
flowchart TD
    A["Nuovo indirizzo salvato nel Profilo,<br>con la password attuale"] --> B{"Email e LIBREFOLIO_PUBLIC_URL<br>entrambi utilizzabili?"}
    B -->|"no"| C["L'indirizzo cambia subito<br>(Cambi di indirizzo email, sotto)"]
    B -->|"sì"| D["Link di 24 ore al NUOVO indirizzo,<br>avviso a quello vecchio"]
    D --> E{"Il link si apre: la pagina lo controlla,<br>prima di qualsiasi clic e senza spenderlo"}
    E -->|"non più valido"| X["Dice subito perché,<br>nessun pulsante Conferma"]
    E -->|"nessun accesso"| F["Chiede di accedere<br>con l'account che l'ha richiesto"]
    E -->|"un altro account ha effettuato l'accesso"| H["Dice che il link non è di quell'account;<br>il suo pulsante lo disconnette, poi l'accesso"]
    F -->|"accesso effettuato, di nuovo sulla pagina"| E
    H -->|"accesso effettuato, di nuovo sulla pagina"| E
    E -->|"accesso effettuato a quell'account"| R["Il pulsante Conferma"]
    R -->|"clic"| G["L'indirizzo cambia, verificato;<br>questo browser resta connesso,<br>le altre sessioni terminano"]
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class G ok
```

L'amministratore vede l'account contrassegnato **Cambio email in sospeso** nella scheda [Utenti](../users/index.md), e può revocare il link. Le email di un cambio **completato** vengono inviate quando il clic conferma: vedi sotto.

### 📧 Le due email {: #change-emails }

Una **conferma** con il link al nuovo indirizzo, e un **avviso** «è stato richiesto un cambio» all'indirizzo che l'account ha ora, inviato dopo la risposta. Entrambe si aprono con un semplice «Salve,» e non dicono nulla dell'altro indirizzo; l'avviso non ha link.

La conferma scrive anche il link per esteso sotto il suo pulsante, per i programmi di posta che rimuovono i link dai pulsanti.

### 🔗 Il link {: #change-link }

24 ore, una volta. Viene sostituito, mai accumulato: una nuova richiesta, un «Invia di nuovo» o un annullamento lascia valido solo il più recente; un cambio o una reimpostazione della password, una disattivazione o una revoca da parte di un amministratore ([Link dell'account](../users/account_links.md#account-links)) lo terminano.

### 👤 Chi può confermare {: #change-who-confirms }

Solo l'account che l'ha chiesto, con accesso effettuato. Appena il link si apre, la pagina lo controlla senza spenderlo:

- senza quella sessione, chiede di accedere;
- con quella di un altro account, dice che il link non è di quell'account, mai di chi sia;
- un link non più valido dice perché a chiunque.

Solo il clic su **Conferma** cambia qualcosa, quindi un programma di posta che apre i link da solo non conferma nulla.

### 🚫 Un indirizzo occupato {: #change-taken-address }

Non riservato mentre attende. Se un altro account lo prende prima, il link smette di funzionare, e un «Invia di nuovo» è rifiutato. La pagina lo comunica al clic su **Conferma**: il controllo all'apertura non guarda l'indirizzo.

### 🚦 Limiti {: #change-limits }

- **Per account**: 5 email di conferma all'ora, e «Invia di nuovo» non prima di 60 secondi dall'ultima.
- **Per la nuova casella**: 3 all'ora, comunque sia scritto l'indirizzo ([Password dimenticate](forgot_password.md#forgot-password)).
- **Per la vecchia casella**: 3 avvisi «è stato richiesto un cambio» all'ora, a parte gli avvisi di un cambio completato.
- Il [limite orario](../email/index.md) dell'istanza.

Superato un limite la richiesta è rifiutata (`429`, con l'attesa) e nulla viene scritto.

### ⚠️ Quando l'email non parte {: #change-email-fails }

Il rifiuto o il silenzio del server termina la richiesta: il link è revocato e nulla attende (`502`); un limite esaurito è un `429`. **Mai** un fallback al cambio immediato: salterebbe il controllo. Le email che non sono partite non contano per alcun limite.

### 🏢 Il proprietario di un'istanza gestita {: #change-managed-owner }

Invariato: non può cambiare il proprio indirizzo dal Profilo, e il cambio effettuato dall'host viene confermato con un link che riceve al nuovo indirizzo, senza bisogno di sessione ([Cambi di indirizzo email](#email-change-notice)).

Se l'email con quel link non è partita, o il link è scaduto, chi gestisce il server ne invia uno nuovo con [`user owner-link`](../users/command_line/owner_link.md#owner-link). Il link non è mai nel log.

---

## 🔔 Cambi di indirizzo email {: #email-change-notice }

Quando l'indirizzo email di un account è cambiato, in [Profilo](../../user/settings/profile/index.md), LibreFolio scrive due brevi email, nella lingua dell'account: un **avviso** all'indirizzo che l'account aveva **prima**, e una **conferma** al **nuovo** indirizzo, che ora è quello dell'account. Quando il cambio ha atteso una [conferma](#email-change-verified), queste due partono una volta effettuato il clic.

```mermaid
---
config:
  layout: elk
---
flowchart TD
    CH["Cambio di indirizzo email<br>nel Profilo"] --> OK["Il cambio va a buon fine:<br>la risposta non attende mai l'email"]
    OK --> CASE{"Sono cambiate solo le maiuscole<br>delle lettere A-Z?"}
    CASE -->|"sì: non è un cambio"| SKIP["Nessun avviso"]
    CASE -->|"no"| LIM{"3 cambi all'ora<br>per l'account superati?"}
    LIM -->|"sì"| SKIP
    LIM -->|"no"| EN{"Email attiva?"}
    EN -->|"no"| LOG["Nulla: una riga informativa<br>nel log, non un avviso"]
    EN -->|"sì"| SEND["Avviso al vecchio indirizzo,<br>nella lingua dell'account"]
    SEND --> NEW["Conferma al nuovo indirizzo,<br>nella lingua dell'account"]
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class SEND,NEW ok
```

| | L'avviso e la conferma |
| --- | --- |
| **Destinatari** | L'avviso al vecchio indirizzo, poi la conferma al nuovo. Ognuna procede per conto proprio: se una non può partire, l'altra parte comunque, e nessuna delle due annulla il cambio. |
| **Cosa non dicono** | L'avviso non mostra nulla del nuovo indirizzo, nemmeno il dominio; la conferma nulla del vecchio. Nessuna delle due ha il nome utente: entrambe si aprono con un semplice «Salve,» ([Note di sicurezza](../email_troubleshooting/security.md#security)). |
| **Cosa dice l'avviso** | Che l'indirizzo è cambiato. Se il proprietario non ha fatto il cambio, qualcuno potrebbe stare usando il suo account: deve cambiare la password subito se ancora può, e dirlo a te. Nessun link. |
| **Cosa dice la conferma** | Che questo indirizzo è ora quello dell'account: con esso si accede e lì arrivano le sue email. A chi non ha un account sull'istanza viene detto che qualcuno ha digitato l'indirizzo per errore, e di dirlo a te. Nessun link. |
| **Nome dell'istanza** | L'host di `LIBREFOLIO_PUBLIC_URL`, con la sua porta se ne ha una, o «LibreFolio» quando la variabile non è impostata o non può essere usata: senza link, l'avviso non ne ha bisogno. |
| **Limite orario** | Conta come qualsiasi email. |
| **3 all'ora per account e per casella** | 3 cambi con email all'ora per account, e 3 email all'ora per casella, comunque sia scritto il suo indirizzo ([Password dimenticate](forgot_password.md#forgot-password)). Una casella oltre il suo limite non riceve nulla, l'altro indirizzo riceve comunque la sua email. Senza questi limiti, un account potrebbe puntare la sua email a qualsiasi indirizzo e cambiarlo di nuovo, per far sì che la tua istanza scriva a quell'indirizzo. |
| **Maiuscole** | `Anna@example.com` per `anna@example.com` non è un cambio di indirizzo: nessuna email parte. Le lettere accentate contano come diverse: `Émile@example.com` per `émile@example.com` è un cambio, con il suo avviso. |
