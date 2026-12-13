# ➕ Create and List Users {: #create-and-list-users }

```bash
# Create an administrator account
pipenv run ./dev.py user create <username> <email> <password>

# Create a regular account
pipenv run ./dev.py user create <username> <email> <password> --role user

# List all users: ID, username, email, active, administrator
pipenv run ./dev.py user list
```

`user list` prints, for each account: ID, username, email, active, administrator.

- 👑 `user create` creates an **administrator**; with `--role user`, a regular account. People can also sign up on their own: **Register here** on the login page while **Registration** is **Open** (on a new instance, also until the first account exists), or with an [invitation link](invite.md#invite) ([Who Can Sign Up](../../settings/registration.md#registration)).
- 🔒 Password: same rules as in the app and the API. At least 8 characters, with an upper-case letter, a lower-case letter, a digit and a symbol. Letters and digits of any alphabet count (`É`, `é`); a symbol is any character that is neither a letter, a number nor a space (`!`, `_`, `€`).
- ❌ An invalid password changes nothing: the command prints `Password does not meet security requirements:` and one line per rule missed, starting with the rule's code (`digit: the password must contain a digit`), then exits with `1`.
- 🔤 Username: 3 to 50 characters, without `@` (at sign-in, anything containing `@` is read as an email address). Spaces, accented letters, `.`, `_`, `-`, `+` are fine.
- ❌ Refused, each with exit `1` and changing nothing:
    - `A username cannot contain @: the sign-in reads it as an email address`;
    - `A username must be 3 to 50 characters long`;
    - `Username already taken`;
    - `Email already registered`: another account has that address, or the address is another account's username ([`user set-email`](set_email.md#set-email)), in any capitals.
- 📏 At the [user limit](../../configuration_accounts/user_limit.md#user-limit), `user create` warns `The instance is at its limit (LIBREFOLIO_MAX_USERS: 5 of 5 places taken): the command line creates the account anyway`, then creates the account: the command line is how you go past the limit.
