# ⚙️ Problemi di configurazione {: #configuration-problems }

**Dove: il file `.env` di LibreFolio.** La scheda **Email** indica il nome della variabile; il codice è nel log, subito dopo `Starting LibreFolio`.
Dopo ogni correzione: riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`.

| Cosa vedi (scheda) | Codice | Perché | Cosa fare |
| --- | --- | --- | --- |
| `LIBREFOLIO_SMTP_HOST` non è un nome di server valido… | `SMTP_HOST_INVALID` | Non è solo un nome o un indirizzo IP | `smtp.example.com`, non `smtp://smtp.example.com`, `smtp.example.com:587` o `user@smtp.example.com`. La porta va in `LIBREFOLIO_SMTP_PORT`; un indirizzo IPv6 senza parentesi quadre. |
| `LIBREFOLIO_SMTP_TLS` deve essere starttls, tls o none. | `SMTP_TLS_INVALID` | Parola non consentita | Una delle tre. Crittografia dal primo byte, porta 465: `tls`. |
| `LIBREFOLIO_SMTP_PORT` deve essere un numero intero da 1 a 65535. | `SMTP_PORT_INVALID` | Fuori intervallo o non numerico | Solo cifre, oppure rimuovi la riga: si applica la porta della modalità. |
| Il file della password indicato da `LIBREFOLIO_SMTP_PASSWORD_FILE` non può essere letto. | `SMTP_PASSWORD_UNREADABLE` | Il file non esiste in quel percorso (con Docker, il percorso dentro il container), l'utente che esegue LibreFolio non può leggerlo, è vuoto o formato solo da spazi, non è UTF-8, o è più grande di 64 KiB | Il log dice quale: file system o percorso. |
| `LIBREFOLIO_SMTP_USER` è impostata da sola… (o `LIBREFOLIO_SMTP_PASSWORD`) | `SMTP_CREDENTIALS_INCOMPLETE` | Utente senza password o viceversa. Una password da `LIBREFOLIO_SMTP_PASSWORD_FILE` vale come `LIBREFOLIO_SMTP_PASSWORD` | Entrambe, o nessuna. |
| `LIBREFOLIO_SMTP_FROM` manca… | `SMTP_FROM_MISSING` | Obbligatoria appena imposti un server | Aggiungi il mittente. |
| `LIBREFOLIO_SMTP_FROM` deve essere un solo indirizzo… | `SMTP_FROM_INVALID` | Elenco o interruzione di riga | Un solo indirizzo, con o senza nome: `LibreFolio <noreply@example.com>`. |
| `LIBREFOLIO_SMTP_REPLY_TO` deve essere un solo indirizzo. | `SMTP_REPLY_TO_INVALID` | Stessa regola del mittente | Un solo indirizzo, oppure rimuovi la riga. |
| `LIBREFOLIO_SMTP_MAX_PER_HOUR` deve essere un numero intero di almeno 1. | `SMTP_MAX_PER_HOUR_INVALID` | Non è un numero intero ≥ 1 | Solo cifre, almeno `1`. Per fermare l'invio, rimuovi invece `LIBREFOLIO_SMTP_HOST`. |
| `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` deve essere un numero intero di almeno 1. | `SIGNUP_EMAILS_PER_ADDRESS_INVALID` | Non è un numero intero ≥ 1. Come le altre, disattiva l'email finché non correggi il valore; il server si avvia comunque | Solo cifre, almeno `1`, oppure rimuovi la riga: predefinito `20`. |
