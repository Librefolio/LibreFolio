# ➕ Crear y listar usuarios {: #create-and-list-users }

```bash
# Create an administrator account
pipenv run ./dev.py user create <username> <email> <password>

# Create a regular account
pipenv run ./dev.py user create <username> <email> <password> --role user

# List all users: ID, username, email, active, administrator
pipenv run ./dev.py user list
```

`user list` muestra, para cada cuenta: ID, nombre de usuario, email, activo, administrador.

- 👑 `user create` crea un **administrador**; con `--role user`, una cuenta normal. Las personas también pueden registrarse por su cuenta: **Registrarse aquí** en la página de inicio de sesión mientras el **Registro** esté **Abierto** (en una instancia nueva, también hasta que exista la primera cuenta), o con un [enlace de invitación](invite.md#invite) ([Quién puede registrarse](../../settings/registration.md#registration)).
- 🔒 Contraseña: las mismas reglas que en la aplicación y en la API. Al menos 8 caracteres, con una letra mayúscula, una letra minúscula, un dígito y un símbolo. Cuentan las letras y los dígitos de cualquier alfabeto (`É`, `é`); un símbolo es cualquier carácter que no sea una letra, un número ni un espacio (`!`, `_`, `€`).
- ❌ Una contraseña no válida no cambia nada: el comando imprime `Password does not meet security requirements:` y una línea por cada regla incumplida, empezando por el código de la regla (`digit: the password must contain a digit`), y después sale con `1`.
- 🔤 Nombre de usuario: de 3 a 50 caracteres, sin `@` (al iniciar sesión, todo lo que contenga `@` se lee como una dirección de email). Se admiten espacios, letras acentuadas, `.`, `_`, `-`, `+`.
- ❌ Rechazados, cada uno con salida `1` y sin cambiar nada:
    - `A username cannot contain @: the sign-in reads it as an email address`;
    - `A username must be 3 to 50 characters long`;
    - `Username already taken`;
    - `Email already registered`: otra cuenta tiene esa dirección, o la dirección es el nombre de usuario de otra cuenta ([`user set-email`](set_email.md#set-email)), con cualquier combinación de mayúsculas.
- 📏 Al alcanzar el [límite de usuarios](../../configuration_accounts/user_limit.md#user-limit), `user create` advierte `The instance is at its limit (LIBREFOLIO_MAX_USERS: 5 of 5 places taken): the command line creates the account anyway` y después crea la cuenta: la línea de comandos es la forma de superar el límite.
