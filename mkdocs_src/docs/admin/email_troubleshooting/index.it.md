# 🛠️ Email: quando non funziona

Pagina di diagnosi: le email non partono.
Per ogni errore trovi **cosa vedi**, **perché** e **cosa fare**, con il luogo in cui intervenire.

Come configurare l'email e la sua email di prova: [Email](../email/index.md).
I messaggi che LibreFolio invia: [Email: collegamenti e messaggi](../email_flows/index.md).

---

## 🛠️ Quando non funziona {: #troubleshooting }

Due tipi di problema:

| Cosa vedi | Perché | Dove guardare |
| --- | --- | --- |
| Stato **Non funzionante** non appena apri la scheda **Email** | Una variabile che LibreFolio non può usare | [Problemi di configurazione](configuration.md#configuration-problems) |
| L'errore appare solo quando invii un'email | Il server SMTP rifiuta l'email o non risponde | [Errori di invio](sending.md#sending-errors) |

Una configurazione che non può essere usata disattiva solo l'email: il server si avvia come al solito e tutto il resto funziona.

Dove intervenire, nelle tabelle di questa pagina:

| Dove | Cosa | Dopo |
| --- | --- | --- |
| **`.env`** — il file `.env` di LibreFolio ([dove si trova](../email/index.md#where-it-lives)) | Le variabili `LIBREFOLIO_SMTP_…` e `LIBREFOLIO_PUBLIC_URL` | Riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`. |
| **Server SMTP** — il server o il provider | Login, mittenti consentiti, certificato, relay | Prova di nuovo l'email di prova. |
| **Interfaccia** — **Impostazioni › Amministrazione › Email**, [Profilo](../../user/settings/profile/index.md), [Utenti e inviti](../users/accounts.md#actions) | Stato, email di prova, il tuo indirizzo, gli account | Nessun riavvio. |
| **Log** | La risposta esatta del server e il codice | [Cosa dice il log](logs.md#logs): dove leggerlo. |

---

## 🔗 Correlati {: #related }

- 📄 **[Email](../email/index.md)** — Dove si trova la configurazione, Le variabili, Esempi, …
- 📄 **[Email: collegamenti e messaggi](../email_flows/index.md)** — Email con un collegamento, Collegamenti inviati da un amministratore, Password dimenticate, …
