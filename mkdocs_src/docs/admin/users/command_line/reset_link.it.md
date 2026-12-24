# 🔗 Inviare un link di reimpostazione password {: #reset-link }

```bash
pipenv run ./dev.py user reset-link <username>
```

Il comando stampa un link: la persona lo apre e sceglie da sola la nuova password, invece di ricevere quella scelta da te con `user reset` ([cosa vede](../../../user/getting-started/sign-in.md#password-reset-link)).

- ⏱️ Il link funziona una sola volta, per 30 minuti. Un nuovo link per lo stesso account annulla quelli precedenti; un cambio della password o dell'email dell'account — nel Profilo dell'utente, oppure con `user reset` o `user set-email` — li annulla tutti.
- 🚪 Una volta impostata la nuova password, ogni dispositivo connesso viene disconnesso, come con `user reset`. Creare il link non disconnette nessuno.
- 🌐 Con `LIBREFOLIO_PUBLIC_URL` il link è completo; senza, si ottiene solo il percorso (`/reset-password#token=…`), come per gli [inviti](invite.md#invite).
- 🪪 Con un [provider di accesso](../../configuration_accounts/sso.md#sso): per un account che non ha una password che può usare, la pagina collega anche l'utente della persona presso il provider ([Un link per rientrare](../reset_links.md#way-back)). Per ogni altro account, questo link imposta solo una password.
