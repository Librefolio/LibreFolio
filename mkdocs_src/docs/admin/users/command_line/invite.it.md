# ✉️ Invitare qualcuno {: #invite }

```bash
# Un link di invito per un account normale
pipenv run ./dev.py user invite

# Un invito per un amministratore, con una nota su a chi è destinato
pipenv run ./dev.py user invite --admin --email anna@example.com
```

Il comando stampa un link che funziona una sola volta, per 7 giorni: invialo alla persona, che lo apre e crea il proprio account con il nome utente, l'email e la password che sceglie ([cosa vede](../../../user/getting-started/register.md#invitation-link)).

- 👑 `--admin`: il nuovo account è un amministratore; senza, è un account normale.
- ✉️ `--email`: solo una nota su a chi è destinato l'invito; la persona può registrarsi con un altro indirizzo.
- 🌐 Con [`LIBREFOLIO_PUBLIC_URL`](../../configuration_accounts/sign_ups.md#accounts) impostata, il link è completo (`https://librefolio.example.com/invite#token=…`). Senza, il comando stampa solo il percorso, `/invite#token=…`, e ricorda di anteporvi l'indirizzo del server (`http://192.168.1.10:6040`).

  Se la variabile è impostata ma non è un indirizzo `http://` o `https://`, il promemoria dice `LIBREFOLIO_PUBLIC_URL is not valid (…)`, con il motivo. Questo vale per ogni link di questa pagina.
- 🔒 La parte segreta viene dopo `#`: i browser non la inviano mai al server, quindi non finisce nei log del server o del proxy. Invia il link per intero.
- 🚪 Gli inviti funzionano con la **Registrazione** **Aperta** o **Su invito**. Con **Chiusa**, il comando si ferma con `Registration is disabled: invitations cannot be created` ed esce con `1`; anche i link già inviati non funzionano.
- 📏 Un invito occupa un posto del [limite utenti](../../configuration_accounts/user_limit.md#user-limit) finché non viene usato o revocato, o finché non scade. Al limite, il comando avvisa, poi crea comunque l'invito.
- ⏳ Nessun comando annulla un invito: un link che nessuno ha usato scade dopo 7 giorni. Prima, **Revoca** nella scheda [Utenti](../account_links.md#account-links), oppure tramite l'API: `GET /api/v1/users/account-links` elenca ogni link di account con il suo stato, `DELETE /api/v1/users/account-links/<id>` ne revoca uno aperto.
