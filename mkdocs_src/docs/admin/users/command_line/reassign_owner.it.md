# 🗝️ Restituire un'istanza gestita al suo proprietario {: #reassign-owner }

```bash
pipenv run ./dev.py user reassign-owner <username>
```

Per un'istanza `managed` il cui indirizzo del proprietario è stato confermato per errore, o di cui qualcuno si è impossessato: l'account `<username>` diventa il proprietario, con l'indirizzo di `LIBREFOLIO_ADMIN_EMAIL`. È lo stesso trattamento che un ripristino riserva all'account del proprietario quando ne chiude la password.

- 👑 L'account assume l'indirizzo di `LIBREFOLIO_ADMIN_EMAIL`, diventa un amministratore attivo e l'unico proprietario: il contrassegno di proprietario di qualsiasi altro account viene rimosso.
- 🔑 La sua password smette di funzionare e le sue sessioni terminano; ogni link dell'account viene annullato, compresi i [link di reimpostazione](reset_link.md#reset-link).
- 🪪 I suoi collegamenti al [provider di accesso](../../configuration_accounts/sso.md#sso) vengono eliminati: chi entrava da lì resta fuori. Il proprietario può collegare di nuovo il proprio utente dal Profilo.
- 📧 Un link di reimpostazione password viene inviato per email a quell'indirizzo: il proprietario lo apre e sceglie una password. Il comando non stampa mai il link.

  Se l'email non può partire, l'avviso nel terminale dice perché, senza il link: ripara l'email, poi invia un nuovo link con [`user owner-link`](owner_link.md#owner-link).
- 🔓 Quando un ripristino non è riuscito a dare un account al proprietario, il comando sistema anche quello: LibreFolio torna a servire appena lo riavvii.
- ❌ Rifiutato, con uscita `1` e senza cambiare nulla:
    - un'istanza che non è `managed`: `This instance is not managed (LIBREFOLIO_PROFILE): the command is for managed instances only`;
    - `LIBREFOLIO_ADMIN_EMAIL` non impostata: `LIBREFOLIO_ADMIN_EMAIL is not set: it holds the address the owner must have`;
    - un nome utente sconosciuto: `User '<username>' not found`;
    - un altro account che ha già quell'indirizzo, o lo ha come nome utente: `Another account already has the address of LIBREFOLIO_ADMIN_EMAIL, or has it as its username: free it first with user set-email`. Liberalo prima con [`user set-email`](set_email.md#set-email).
    - il proprietario viene impostato proprio in quel momento, da un avvio o da un altro comando (`restore_in_use`): esegui di nuovo il comando.
    - un altro ripristino, confermato sopra quello che aspetta il proprietario, non è finito (`restore_already_pending`; `restore_in_use` quando un avvio si è interrotto a metà): fai ciò che dice il comando, poi eseguilo di nuovo.
