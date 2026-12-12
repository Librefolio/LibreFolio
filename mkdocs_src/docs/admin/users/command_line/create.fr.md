# ➕ Créer et lister les utilisateurs {: #create-and-list-users }

```bash
# Créer un compte administrateur
pipenv run ./dev.py user create <username> <email> <password>

# Créer un compte ordinaire
pipenv run ./dev.py user create <username> <email> <password> --role user

# Lister tous les utilisateurs : ID, nom d’utilisateur, e-mail, actif, administrateur
pipenv run ./dev.py user list
```

`user list` affiche, pour chaque compte : ID, nom d’utilisateur, e-mail, actif, administrateur.

- 👑 `user create` crée un **administrateur** ; avec `--role user`, un compte ordinaire. Les personnes peuvent aussi s’inscrire elles-mêmes : **S’inscrire ici** sur la page de connexion tant que **Inscription** est **Ouverte** (sur une nouvelle instance, également jusqu’à ce que le premier compte existe), ou avec un [lien d’invitation](invite.md#invite) ([Qui peut s’inscrire](../../settings/registration.md#registration)).
- 🔒 Mot de passe : mêmes règles que dans l’application et l’API. Au moins 8 caractères, avec une lettre majuscule, une lettre minuscule, un chiffre et un symbole. Les lettres et les chiffres de tout alphabet comptent (`É`, `é`) ; un symbole est tout caractère qui n’est ni une lettre, ni un chiffre, ni un espace (`!`, `_`, `€`).
- ❌ Un mot de passe invalide ne change rien : la commande affiche `Password does not meet security requirements:` et une ligne par règle non respectée, en commençant par le code de la règle (`digit: the password must contain a digit`), puis quitte avec le code de sortie `1`.
- 🔤 Nom d’utilisateur : 3 à 50 caractères, sans `@` (à la connexion, tout ce qui contient `@` est lu comme une adresse e-mail). Les espaces, les lettres accentuées, `.`, `_`, `-`, `+` sont acceptés.
- ❌ Refusés, chacun avec le code de sortie `1` et sans rien modifier :
    - `A username cannot contain @: the sign-in reads it as an email address` ;
    - `A username must be 3 to 50 characters long` ;
    - `Username already taken` ;
    - `Email already registered` : un autre compte a cette adresse, ou l’adresse est le nom d’utilisateur d’un autre compte ([`user set-email`](set_email.md#set-email)), quelles que soient les majuscules.
- 📏 À la [limite d’utilisateurs](../../configuration_accounts/user_limit.md#user-limit), `user create` avertit `The instance is at its limit (LIBREFOLIO_MAX_USERS: 5 of 5 places taken): the command line creates the account anyway`, puis crée le compte : la ligne de commande est le moyen de dépasser la limite.
