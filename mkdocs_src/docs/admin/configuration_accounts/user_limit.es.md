# 📏 Cuando la instancia está llena {: #user-limit }

Cuando las cuentas activas, las invitaciones pendientes, las cuentas a la espera de la verificación de su correo y un
[administrador inicial](initial_admin.md#initial-admin) a la espera de su configuración alcanzan `LIBREFOLIO_MAX_USERS`:

- nadie puede registrarse sin una invitación, sea cual sea el modo de [Registro](../settings/registration.md);
- un enlace de invitación ya enviado sigue funcionando: su plaza se contó cuando se creó;
- los administradores no pueden crear invitaciones ni reactivar cuentas, salvo desde la
  [línea de comandos](../users/command_line/index.md): `user create`, `user invite` y `user activate` imprimen una advertencia
  y después continúan.

    `user activate` no imprime ninguna para una cuenta que ya ocupa su plaza: una
    a la espera de la verificación de su correo mientras su enlace está vigente, o el administrador inicial a la espera
    de su configuración.

Se libera una plaza cuando se desactiva o se elimina una cuenta, cuando se revoca o
caduca una invitación, o cuando caduca el enlace de una cuenta a la espera de la verificación de su correo (consulta
[Verificación por correo](../email_flows/verification.md#verification)). La primera cuenta de una instancia nueva siempre se puede
crear.

---

## 📉 Cuando el plan se reduce {: #user-limit-over }

Si las cuentas **activas** superan `LIBREFOLIO_MAX_USERS` — porque bajaste el límite y reiniciaste, o porque
restauraste una copia de seguridad con más usuarios de los que permite el límite — la instancia está *por encima del límite*. LibreFolio
no elimina a nadie: pide a un administrador que elija.

- **A quién afecta**: solo a `active > limit`. Con exactamente tantas cuentas activas como el límite, no pasa
  nada. Las invitaciones y las cuentas a la espera de su verificación ocupan plazas pero nunca inician este estado.
- **Qué ve todo el mundo** hasta que se hace la elección: un mensaje de que un administrador tiene que elegir quién
  conserva el acceso. Nadie excepto un administrador entra, y los administradores no ven nada más que esta
  elección.
- **Con un [proveedor de acceso](sso.md#sso)**, su botón funciona para quien ya tiene una cuenta vinculada, con la
  misma regla; nadie obtiene una cuenta nueva ni un vínculo nuevo hasta que se hace la elección ([En una instancia bloqueada o llena](sso_people.md#closed)).
- **Un límite que LibreFolio no puede leer** (`LIBREFOLIO_MAX_USERS=abc`, `0`) nunca inicia este estado: el servidor
  no arranca hasta que corrijas el valor, así que una errata no puede dejar a todo el mundo fuera.

**Dónde**: en la aplicación, como administrador.

1. Inicia sesión. Antes de cualquier otra página, aparece la lista de las cuentas activas, con un contador de las cuentas elegidas
   frente a las que permite el límite. Tú estás marcado y no se te puede desmarcar.

    Cada fila indica cuántos brókeres posee la cuenta **en solitario**: esos brókeres se quedan, pero nadie más puede acceder
    a ellos hasta que se reactive la cuenta.
2. Antes que nada, haz la copia de seguridad completa: la misma página la ofrece, para que los datos se puedan sacar antes de que se
   desactive a nadie.
3. Elige quién conserva el acceso y después pulsa **Desactiva a los demás y continúa**. La página indica cuántas
   invitaciones cancelará antes de que confirmes.

   Resultado: las cuentas no elegidas se **desactivan**, no se eliminan: se cierra su sesión, no pueden iniciar sesión y
   conservan todos sus datos; puedes reactivar una cuando se libere una plaza
   ([Cuando la instancia está llena](#user-limit)). Las invitaciones pendientes se cancelan, de la más reciente a la más antigua, solo en la medida en que
   las cuentas elegidas necesiten sus plazas.

No hace falta ningún paso especial tras una restauración: las cuentas restauradas se cuentan del mismo modo.
