# 📧 Cambiar la dirección de email de una cuenta {: #set-email }

```bash
pipenv run ./dev.py user set-email <username> <new_email>
```

El mismo cambio que un email nuevo en el [Perfil](../../../user/settings/profile/email-change.md#email-change) del usuario, pero sin su contraseña: para alguien que no puede cambiar su dirección por sí mismo, o para separar dos cuentas que comparten una ([Dos cuentas con la misma dirección de email](../../cli_tools/email_case_conflict.md#email-case-conflict)).

- 🔤 Una dirección pertenece a una sola cuenta, sean cuales sean sus mayúsculas: `Anna@example.com` y `anna@example.com` son la misma dirección. Solo se comparan así las letras A-Z, no las acentuadas: `Émile@example.com` y `émile@example.com` son dos direcciones distintas.
- 🚪 Una dirección nueva desconecta la cuenta de todos los dispositivos, cancela todos los enlaces de restablecimiento de contraseña y todos los enlaces de cambio de email pendientes, y se registra como no verificada; la cuenta puede seguir iniciando sesión. No toca la contraseña. La misma dirección con otras mayúsculas solo cambia cómo está escrita: no se desconecta a nadie y sigue verificada.
- 👑 En el administrador inicial que aún espera su enlace de configuración, la dirección nueva también invalida ese enlace: la cuenta sigue esperando, y [`user setup-link`](setup_link.md#setup-link) le da uno nuevo.

  Mientras `LIBREFOLIO_ADMIN_EMAIL` esté definida, cada arranque del servidor vuelve a dar a la cuenta en espera esa dirección: cambia también la variable, o el siguiente arranque devolverá la dirección antigua e invalidará también el enlace nuevo.
- ❌ Rechazado, con salida `1` y sin cambiar nada:
    - una dirección que ya tiene otra cuenta, con cualquier combinación de mayúsculas (`Email already registered`);
    - una dirección que es el nombre de usuario de otra cuenta, con cualquier combinación de mayúsculas (mismo error). Una cuenta creada por una versión anterior puede tener una `@` en su nombre de usuario ([Nombres de usuario con una @](../accounts.md#usernames-with-at)): si ese nombre pasó a ser la dirección de alguien, el inicio de sesión, que lee primero una dirección, ya no encontraría esa cuenta;
    - una dirección no válida (`Not an email address`);
    - un nombre de usuario desconocido (`User '<username>' not found`).
- ✅ El propio nombre de usuario de la cuenta no es un obstáculo: puede convertirse en su dirección.
