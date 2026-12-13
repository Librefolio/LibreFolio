# ✉️ Invitar a alguien {: #invite }

```bash
# An invitation link for a regular account
pipenv run ./dev.py user invite

# An invitation for an administrator, with a note of whom it is for
pipenv run ./dev.py user invite --admin --email anna@example.com
```

El comando imprime un enlace que funciona una sola vez, durante 7 días: envíalo a la persona, que lo abre y crea su propia cuenta con el nombre de usuario, el email y la contraseña que elija ([lo que ve](../../../user/getting-started/register.md#invitation-link)).

- 👑 `--admin`: la nueva cuenta es administradora; sin esta opción, es una cuenta normal.
- ✉️ `--email`: solo una nota sobre a quién va dirigida la invitación; la persona puede registrarse con otra dirección.
- 🌐 Con [`LIBREFOLIO_PUBLIC_URL`](../../configuration_accounts/sign_ups.md#accounts) definida, el enlace es completo (`https://librefolio.example.com/invite#token=…`). Sin ella, el comando imprime solo la ruta, `/invite#token=…`, y te recuerda que debes anteponerle la dirección del servidor (`http://192.168.1.10:6040`).

  Si la variable está definida pero no es una dirección `http://` o `https://`, el recordatorio dice `LIBREFOLIO_PUBLIC_URL is not valid (…)`, con el motivo. Esto vale para todos los enlaces de esta página.
- 🔒 La parte secreta va después de `#`: los navegadores nunca la envían al servidor, así que no acaba en los registros del servidor ni del proxy. Envía el enlace completo.
- 🚪 Las invitaciones funcionan con el **Registro** **Abierto** o **Por invitación**. Con **Cerrado**, el comando se detiene con `Registration is disabled: invitations cannot be created` y sale con `1`; los enlaces ya enviados tampoco funcionan.
- 📏 Una invitación ocupa una plaza del [límite de usuarios](../../configuration_accounts/user_limit.md#user-limit) hasta que se usa, se revoca o caduca. Al alcanzar el límite, el comando advierte y después crea la invitación de todos modos.
- ⏳ Ningún comando cancela una invitación: un enlace que nadie usó caduca a los 7 días. Para revocarla antes, **Revocar** en la pestaña [Usuarios](../account_links.md#account-links), o a través de la API: `GET /api/v1/users/account-links` enumera todos los enlaces de cuenta con su estado, `DELETE /api/v1/users/account-links/<id>` revoca uno abierto.
