# 📧 Email {: #email-variables }

- **Variabili `LIBREFOLIO_SMTP_*`**: tutte spiegate in [Email](../email.md#variables).

## `LIBREFOLIO_SMTP_HOST` {: #librefolio-smtp-host }

Opzionale. Il server SMTP che invia le email di LibreFolio, come `smtp.example.com`.

**Predefinito**: _non impostato_: email disattivata.

## `LIBREFOLIO_SMTP_TLS` {: #librefolio-smtp-tls }

Come viene cifrata la connessione al server SMTP: `starttls`, `tls` o `none`. Vedi [Modalità di cifratura](../email.md#encryption-modes).

**Predefinito**: `starttls`.

## `LIBREFOLIO_SMTP_PORT` {: #librefolio-smtp-port }

La porta del server SMTP, solo quando non è quella consueta della sua modalità di cifratura.

**Predefinito**: `587` con `starttls`, `465` con `tls`, `25` con `none`.

## `LIBREFOLIO_SMTP_USER` {: #librefolio-smtp-user }

L'utente per l'accesso al server SMTP, impostato insieme a `LIBREFOLIO_SMTP_PASSWORD` ([Segreti](../configuration_secrets/secrets.md#secrets)).

**Predefinito**: _non impostato_: nessun login.

## `LIBREFOLIO_SMTP_FROM` {: #librefolio-smtp-from }

Il mittente delle email, obbligatorio non appena viene impostato un server.

**Predefinito**: _non impostato_.

## `LIBREFOLIO_SMTP_REPLY_TO` {: #librefolio-smtp-reply-to }

Dove vanno le risposte alle email di LibreFolio.

**Predefinito**: _non impostato_: le risposte vanno al mittente.

## `LIBREFOLIO_SMTP_MAX_PER_HOUR` {: #librefolio-smtp-max-per-hour }

Quante email l'istanza può inviare in un'ora, per processo del server.

**Predefinito**: `50`.

## `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` {: #librefolio-signup-emails-per-address }

Quante email di registrazione un indirizzo client può attivare in un'ora, per processo del server: un numero intero, almeno 1. Vedi [Limiti sulle email di attivazione e reimpostazione della password](../email_flows/activation_limits.md#activation-limits).

**Predefinito**: `20`.

Un unico conteggio per le registrazioni, **Invia di nuovo il link** e **Password dimenticata?**. Superato il limite, un nuovo account viene creato e resta in attesa, e la sua email viene trattenuta.
