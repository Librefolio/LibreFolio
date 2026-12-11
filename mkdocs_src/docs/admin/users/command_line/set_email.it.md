# 📧 Cambiare l'indirizzo email di un account {: #set-email }

```bash
pipenv run ./dev.py user set-email <username> <new_email>
```

Lo stesso cambiamento di una nuova email nel [Profilo](../../../user/settings/profile/email-change.md#email-change) dell'utente, senza la sua password: per chi non può cambiare da solo il proprio indirizzo, o per separare due account che ne condividono uno ([Due account con lo stesso indirizzo email](../../cli_tools/email_case_conflict.md#email-case-conflict)).

- 🔤 Un indirizzo appartiene a un solo account, indipendentemente dalle maiuscole: `Anna@example.com` e `anna@example.com` sono lo stesso indirizzo. Solo le lettere A-Z vengono confrontate così, non quelle accentate: `Émile@example.com` e `émile@example.com` sono due indirizzi diversi.
- 🚪 Un nuovo indirizzo disconnette l'account da ogni dispositivo, annulla ogni link di reimpostazione password e ogni link di cambio email in sospeso, e viene registrato come non verificato; l'account può comunque accedere. Non tocca la password. Lo stesso indirizzo scritto con maiuscole diverse cambia solo il modo in cui è scritto: nessuno viene disconnesso e resta verificato.
- 👑 Sull'amministratore iniziale ancora in attesa del suo link di configurazione, il nuovo indirizzo invalida anche quel link: l'account resta in attesa, e [`user setup-link`](setup_link.md#setup-link) gliene dà uno nuovo.

  Finché `LIBREFOLIO_ADMIN_EMAIL` è impostata, ogni avvio del server ridà all'account in attesa quell'indirizzo: cambia anche la variabile, altrimenti il prossimo avvio riporta il vecchio indirizzo e invalida anche il nuovo link.
- ❌ Rifiutato, con uscita `1` e senza cambiare nulla:
    - un indirizzo che un altro account ha già, indipendentemente dalle maiuscole (`Email already registered`);
    - un indirizzo che è il nome utente di un altro account, indipendentemente dalle maiuscole (stesso errore). Un account creato da una versione precedente può avere una `@` nel nome utente ([Nomi utente con una @](../accounts.md#usernames-with-at)): se quel nome è diventato l'indirizzo di qualcuno, l'accesso, che legge prima un indirizzo, non troverebbe più quell'account;
    - un indirizzo non valido (`Not an email address`);
    - un nome utente sconosciuto (`User '<username>' not found`).
- ✅ Il nome utente dell'account stesso non è un ostacolo: può diventare il suo indirizzo.
