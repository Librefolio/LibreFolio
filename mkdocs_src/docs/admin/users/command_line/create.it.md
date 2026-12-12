# ➕ Creare ed elencare utenti {: #create-and-list-users }

```bash
# Crea un account amministratore
pipenv run ./dev.py user create <username> <email> <password>

# Crea un account normale
pipenv run ./dev.py user create <username> <email> <password> --role user

# Elenca tutti gli utenti: ID, nome utente, email, attivo, amministratore
pipenv run ./dev.py user list
```

`user list` stampa, per ogni account: ID, nome utente, email, attivo, amministratore.

- 👑 `user create` crea un **amministratore**; con `--role user`, un account normale. Le persone possono anche registrarsi da sole: **Registrati qui** nella pagina di accesso mentre la **Registrazione** è **Aperta** (su una nuova istanza, anche finché non esiste il primo account), oppure con un [link di invito](invite.md#invite) ([Chi può registrarsi](../../settings/registration.md#registration)).
- 🔒 Password: stesse regole dell'app e dell'API. Almeno 8 caratteri, con una lettera maiuscola, una minuscola, una cifra e un simbolo. Contano lettere e cifre di qualsiasi alfabeto (`É`, `é`); un simbolo è qualsiasi carattere che non sia una lettera, un numero o uno spazio (`!`, `_`, `€`).
- ❌ Una password non valida non cambia nulla: il comando stampa `Password does not meet security requirements:` e una riga per ogni regola non rispettata, a partire dal codice della regola (`digit: the password must contain a digit`), poi esce con `1`.
- 🔤 Nome utente: da 3 a 50 caratteri, senza `@` (all'accesso, qualsiasi cosa contenga `@` viene letta come indirizzo email). Spazi, lettere accentate, `.`, `_`, `-`, `+` vanno bene.
- ❌ Rifiutati, ciascuno con uscita `1` e senza cambiare nulla:
    - `A username cannot contain @: the sign-in reads it as an email address`;
    - `A username must be 3 to 50 characters long`;
    - `Username already taken`;
    - `Email already registered`: un altro account ha quell'indirizzo, o l'indirizzo è il nome utente di un altro account ([`user set-email`](set_email.md#set-email)), con qualsiasi combinazione di maiuscole.
- 📏 Al [limite utenti](../../configuration_accounts/user_limit.md#user-limit), `user create` avvisa `The instance is at its limit (LIBREFOLIO_MAX_USERS: 5 of 5 places taken): the command line creates the account anyway`, poi crea l'account: la riga di comando è il modo per superare il limite.
