# 🔑 Reimpostare una password o bloccare un account {: #reset-a-password-or-lock-an-account }

```bash
# Imposta una nuova password (stesse regole di user create)
pipenv run ./dev.py user reset <username> <new_password>

# Blocca un account, poi fallo rientrare
pipenv run ./dev.py user deactivate <username>
pipenv run ./dev.py user activate <username>
```

`reset` cambia subito la password; `deactivate` rifiuta l'account dalla sua richiesta successiva.

- ⏱️ `reset` chiude le sessioni aperte: ogni dispositivo viene disconnesso alla sua richiesta successiva. Per escludere qualcuno in modo definitivo, `deactivate`: riattivare l'account non riporta in vita le sue vecchie sessioni.
- 🔗 `reset` annulla anche qualsiasi [link di reimpostazione](reset_link.md#reset-link) ancora aperto per l'account, chiunque lo abbia creato.
- 👑 `deactivate` rifiuta l'ultimo amministratore attivo: `User '<username>' is the last active administrator: promote or activate another administrator first`, uscita `1`.
- 📏 Al [limite utenti](../../configuration_accounts/user_limit.md#user-limit), `activate` di un account disattivato avvisa `… the command line reactivates the account anyway`, poi lo riattiva. Nessun avviso per un account che occupa già il suo posto: uno in attesa della sua email con un link attivo, o l'amministratore iniziale in attesa del suo link di configurazione.
- 📬 Con la verifica email attiva, `activate` fa entrare subito un account in attesa della sua email e `deactivate` termina l'attesa: in entrambi i casi i suoi link di verifica smettono di funzionare (*Verifica email* in [Email](../../email/index.md)).
- 🏁 Sull'[amministratore iniziale](../../configuration_accounts/initial_admin.md#initial-admin) ancora in attesa del suo link di configurazione, `reset` e `activate` lo configurano senza il link e terminano l'attesa in modo definitivo: i suoi link di configurazione vengono invalidati, compreso quello di `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`, e né [`user setup-link`](setup_link.md#setup-link) né un nuovo `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` gliene danno un altro. `activate` da solo lascia un account attivo di cui nessuno conosce la password, finché `reset` o un [link di reimpostazione](reset_link.md#reset-link) non gliene dà una; `reset` da solo lo lascia inattivo, finché non intervieni con `activate`.
- 🚫 Su quello stesso amministratore in attesa, `deactivate` non configura nulla: annulla il link di configurazione, come fa **Annulla link di configurazione** in [Utenti e inviti](../waiting.md#cancel-setup). Stampa `✅ User '<username>' deactivated`; ogni link di configurazione dell'account viene invalidato, compreso quello di `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`, e l'account resta in attesa: [`user setup-link`](setup_link.md#setup-link) gliene dà uno nuovo, e così fa un **nuovo** `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` al successivo avvio. Lo stesso token, a un riavvio, non lo fa: l'istanza lo ha già visto.
- 💬 La schermata **Password dimenticata?** dell'app mostra questo comando per entrambe le installazioni: per Docker la riga `docker compose exec librefolio sh -c 'exec gosu …' sh user reset …` (quella di [`docker exec`](../../docker_advanced/commands.md#docker-exec), eseguita come l'utente del server, non come root); per l'host `./dev.py user reset …`, dopo `pipenv shell` o con `pipenv run` davanti. Quando l'istanza può inviare per email un link di reimpostazione, la schermata mostra solo il modulo email, senza i comandi ([Password dimenticate](../../email_flows/forgot_password.md#forgot-password)).
