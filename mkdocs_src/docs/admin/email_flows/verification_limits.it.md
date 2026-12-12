# 📏 Limiti delle email di verifica {: #verification-limits }

I controlli di **Invia di nuovo il link** sono nel diagramma di [Verifica email](verification.md#verification); qui i numeri, e cosa vede chi li supera.

| Limite | Superato |
| --- | --- |
| `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` email all'ora (20 per impostazione predefinita) dallo stesso indirizzo, contando le email che partono: le registrazioni, **Invia di nuovo il link** con la password corretta e **Password dimenticata?** per un account che esiste. Un indirizzo IPv6 conta per il suo /64. | I successivi nuovi account vengono comunque creati e attendono, ma le loro email non partono: la pagina di accesso lo dice subito dopo la registrazione, con quanto tempo attendere; i proprietari chiedono di nuovo il link dalla pagina di accesso una volta trascorso quel tempo. **Invia di nuovo il link** è rifiutato per lo stesso tempo. |
| Il limite dell'accesso sulle password errate, condiviso con la pagina di accesso: 10 ogni 15 minuti per lo stesso nome utente o indirizzo email, 50 dallo stesso indirizzo ([Accessi falliti](../configuration_accounts/login_limit.md#login-limit)) | Rifiutato prima che la password sia controllata: la pagina dice in quanti minuti riprovare. La password corretta cancella i fallimenti di ciò che è stato digitato. |
| 1 email ogni 5 minuti, e 3 all'ora, per lo stesso account, compresa l'email della registrazione | Rifiutato: la pagina dice in quanti minuti riprovare. |
| 3 email all'ora alla stessa casella, qualunque account riguardino e comunque sia scritto il suo indirizzo ([Password dimenticate](forgot_password.md#forgot-password)): l'email di una registrazione e i link inviati di nuovo allo stesso modo, e solo le email che sono partite | **Invia di nuovo il link** è rifiutato: la pagina dice in quanti minuti riprovare. Dopo una registrazione, l'account è creato e attende, ma nessuna email parte, e nulla lo dice al proprietario: la pagina mostra il suo testo abituale, che già dice cosa fare (controlla la cartella spam, poi accedi per ottenere un nuovo link). |
| Il limite orario dell'istanza, `LIBREFOLIO_SMTP_MAX_PER_HOUR` | Rifiutato finché un'email non rientra di nuovo. Una registrazione fatta mentre è esaurito è trattenuta come una oltre il limite del suo indirizzo. |
| Un posto libero, una volta scaduto il link dell'account | Rifiutato: al proprietario viene detto di chiedere a te. |

**Cosa resta invisibile** dopo una registrazione. Nessuno di questi raggiunge la pagina:

- il limite della casella di 3 email di verifica all'ora;
- il limite orario dell'istanza, quando è esaurito solo dopo la risposta (esaurito prima, la pagina lo dice: l'email è trattenuta);
- un errore SMTP;
- email o `LIBREFOLIO_PUBLIC_URL` che hanno smesso di funzionare nel frattempo;
- un riavvio.

Solo il log lo dice ([Cosa dice il log](../email_troubleshooting/logs.md#logs)):

```text
Verification email: not sent
Verification email: the request failed
```

Un riavvio prima che l'email parta non lascia alcuna riga.
L'account resta in attesa con la sua email trattenuta, e **Invia di nuovo il link** lo recupera: è per questo che il testo della pagina dice alla persona cosa fare quando non arriva nulla.

!!! info "🔍 Perché il limite della casella non viene controllato prima della risposta"

    È deliberato. Una registrazione che rispondesse diversamente quando la casella ha appena ricevuto email
    direbbe a chiunque si registri con l'indirizzo di qualcun altro se quella casella le sta ricevendo.

Inoltre:

- un link la cui email non è partita non conta né per l'account né per la casella;
- se l'account smette di attendere nel frattempo (indirizzo confermato, o un amministratore lo ha attivato o disattivato), nessun nuovo link viene inviato;
- i limiti per indirizzo e per casella sono tenuti nella memoria di ciascun processo del server (ognuno ha il proprio conteggio; un riavvio li dimentica), e dietro un reverse proxy l'indirizzo che conta segue le regole di [Password dimenticate](forgot_password.md#forgot-password).
