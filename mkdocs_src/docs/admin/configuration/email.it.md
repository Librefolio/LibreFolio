# 📧 Email {: #email-variables }

Le variabili dell'email: il server SMTP attraverso cui LibreFolio invia, il suo login, il mittente, i limiti orari. Da dove cominciare, passo dopo passo: [Email](../email/index.md).

**Nel `.env`**, sezione `# Email`. `.env.example` le elenca commentate: copia le righe che ti servono.
{: #variables }

**Vuoto equivale a non impostato**: un valore vuoto, o di soli spazi, conta come non impostato.

## `LIBREFOLIO_SMTP_HOST` {: #librefolio-smtp-host }

Il server SMTP. Senza, l'email è disattivata.

**Predefinito**: non impostato: email disattivata

Un nome host, come `smtp.example.com`, o un indirizzo IP, e nient'altro: niente `smtp://`, niente `user@`, niente `:587`, niente percorso. Un indirizzo IPv6 senza parentesi quadre, come `fd00::25`.

## `LIBREFOLIO_SMTP_TLS` {: #librefolio-smtp-tls }

Come viene cifrata la connessione al server. Vedi [Modalità di crittografia](#encryption-modes).

**Predefinito**: `starttls`.

`starttls`, `tls` o `none`, in maiuscolo o no.

## `LIBREFOLIO_SMTP_PORT` {: #librefolio-smtp-port }

Impostala solo se il server usa una porta diversa da quella della sua modalità.

**Predefinito**: `587` con `starttls`, `465` con `tls`, `25` con `none`.

Un numero intero da 1 a 65535.

## `LIBREFOLIO_SMTP_USER` {: #librefolio-smtp-user }

Il login del tuo account sul server SMTP.

**Predefinito**: non impostato: nessun login.

**Il login va in coppia**: `LIBREFOLIO_SMTP_USER` insieme a una password, o nessuno dei due per un server che
accetta posta senza login.

## `LIBREFOLIO_SMTP_PASSWORD` {: #librefolio-smtp-password }

La password di quel login, usata esattamente come scritta, spazi inclusi. Oppure `LIBREFOLIO_SMTP_PASSWORD_FILE`: il percorso di
un file che la contiene.

**Predefinito**: non impostato.

**La password in un file**: `LIBREFOLIO_SMTP_PASSWORD_FILE` segue [Segreti nei file](../configuration_secrets/secrets.md#secret-files).
La password è il testo del file così com'è, qualunque carattere contenga, senza le interruzioni di riga alla
fine.

Imposta una sola delle due: se sono impostate entrambe, vince `LIBREFOLIO_SMTP_PASSWORD`, il file viene ignorato e il log di avvio
contiene un avviso. A differenza di `JWT_SECRET_FILE`, un file della password che non può essere letto non blocca il server: l'email resta
disattivata finché non viene corretto.

## `LIBREFOLIO_SMTP_FROM` {: #librefolio-smtp-from }

Il mittente: un indirizzo, con o senza nome, come `LibreFolio <noreply@example.com>` o `noreply@example.com`.

**Predefinito**: obbligatorio con un server.

## `LIBREFOLIO_SMTP_REPLY_TO` {: #librefolio-smtp-reply-to }

L'indirizzo a cui vanno le risposte.

**Predefinito**: non impostato: le risposte vanno al mittente.

## `LIBREFOLIO_SMTP_MAX_PER_HOUR` {: #librefolio-smtp-max-per-hour }

Quante email LibreFolio può inviare in un'ora, per processo del server.

**Predefinito**: `50`.

Un numero intero, almeno 1.

**I limiti orari contano per processo del server**, sugli ultimi 60 minuti, in memoria:
`LIBREFOLIO_SMTP_MAX_PER_HOUR` e `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` allo stesso modo. Un riavvio
riparte da zero.

`./dev.py server --workers 4` esegue quattro processi, ciascuno con il proprio conteggio:
l'istanza può inviare fino a quattro volte il limite ([Avviare il server](../cli_tools/server.md#start-the-server)).
L'immagine Docker esegue un solo processo.

## `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` {: #librefolio-signup-emails-per-address }

Quante email di registrazione può attivare un indirizzo client in un'ora, per processo del server. Oltre il limite, i nuovi
account vengono creati e restano in attesa, ma le loro email vengono trattenute. Vedi
[Limiti delle email di verifica](../email_flows/verification_limits.md#verification-limits).

**Predefinito**: `20`.

Un numero intero, almeno 1. Non è una variabile SMTP, ma viene controllata con loro e letta solo quando un server è impostato. Conta
come [`LIBREFOLIO_SMTP_MAX_PER_HOUR`](#librefolio-smtp-max-per-hour), per processo del server.

## 🔑 Modalità di crittografia {: #encryption-modes }

| `LIBREFOLIO_SMTP_TLS` | Cosa fa | Porta usuale |
| --- | --- | --- |
| `starttls` (predefinito) | Si connette, poi passa alla crittografia prima di inviare qualsiasi cosa. Un server che non lo offre viene rifiutato: nulla esce in chiaro. | 587 |
| `tls` | Crittografato dal primo byte, detto anche SSL/TLS o SMTPS. | 465 |
| `none` | Nessuna crittografia: messaggi, link e password viaggiano in chiaro. Solo per un relay sulla stessa macchina o sulla tua rete locale. | 25 |

```mermaid
flowchart LR
    L[LibreFolio] -->|"starttls o tls"| S[Server SMTP]
    L -.->|"none: in chiaro"| R[Relay sulla tua rete]
    S --> M[Caselle di posta]
    R --> M
```

La modalità protegge solo il tratto da LibreFolio al server SMTP: da lì, la consegna è compito del server.

- Con `starttls` e `tls`, LibreFolio controlla il certificato del server: deve essere valido ed emesso per il
  nome in `LIBREFOLIO_SMTP_HOST`. Scrivi il nome per cui è emesso il certificato, di solito non l'indirizzo IP.
- La porta segue la modalità, non il contrario: `LIBREFOLIO_SMTP_PORT=465` da sola mantiene `starttls`, che un
  server sulla porta 465 non si aspetta. Per la porta 465, imposta `LIBREFOLIO_SMTP_TLS=tls`.
