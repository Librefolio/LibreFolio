# 🔁 Un nuovo link di configurazione per l'amministratore iniziale {: #setup-link }

```bash
pipenv run ./dev.py user setup-link
```

Il comando stampa un nuovo link di configurazione per l'amministratore creato da `LIBREFOLIO_ADMIN_EMAIL` al primo avvio ([L'amministratore iniziale](../../configuration_accounts/initial_admin.md#initial-admin)), purché nessuno abbia usato il proprio: la persona lo apre, sceglie la password e viene connessa. Usalo quando il link è scaduto, è andato perso o è stato annullato.

- ⏱️ Il link funziona una sola volta, per 72 ore. I link di configurazione precedenti vengono invalidati, compreso quello di `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`.
- 🚫 Dopo un annullamento — **Annulla link di configurazione** in [Utenti e inviti](../waiting.md#cancel-setup), o `user deactivate` sull'amministratore in attesa — l'amministratore è ancora in attesa: questo comando gliene dà uno nuovo.
- 📮 Dopo un nuovo indirizzo per l'amministratore in attesa — `LIBREFOLIO_ADMIN_EMAIL` cambiata prima di un riavvio, oppure [`user set-email`](set_email.md#set-email) — i suoi link, inviati al vecchio indirizzo, vengono invalidati: questo comando gliene dà uno per quello nuovo. Lo stesso indirizzo scritto con maiuscole diverse per le lettere A-Z non cambia nulla: il link continua a funzionare.
- 🔚 Configurato in un altro modo — `user activate`, o una password da `user reset` o da un [link di reimpostazione](reset_link.md#reset-link) — l'amministratore non è più in attesa: i suoi link vengono invalidati per sempre e il comando si ferma con l'errore qui sotto.
- 🌐 Con `LIBREFOLIO_PUBLIC_URL` il link è completo; senza, si ottiene solo il percorso (`/setup#token=…`), come per gli [inviti](invite.md#invite).
- 📧 Il comando stampa solo il link: non invia nessuna email.
- ❌ Senza un amministratore in attesa, il comando si ferma con `No administrator account is waiting for its setup link` ed esce con `1`. Lo stesso se l'amministratore completa la configurazione mentre il comando è in esecuzione: il comando controlla di nuovo poco prima di emettere il link e non ne dà nessuno a un account già configurato.
