# ✅ Verificación de correo electrónico {: #verification }

Con **Requerir verificación de correo electrónico** activado, una cuenta nueva no puede iniciar sesión hasta que su propietario confirme la dirección con un enlace que LibreFolio envía por correo a la cuenta.

**Dónde:** el interruptor está en **Configuración › Administración › Configuración global**, categoría **Seguridad** ([Configuración global](../settings/index.md)). Está desactivado de forma predeterminada.

**El registro:**

```mermaid
flowchart TD
    REG["Registro,<br>también con invitación"] --> SW{"¿Requerir verificación<br>de correo electrónico activado?"}
    SW -->|"no"| ACTIVE["Cuenta activa"]
    SW -->|"sí"| CAN{"¿Puede salir un correo<br>con un enlace?"}
    CAN -->|"no"| NOREG["No se crea ninguna cuenta:<br>El registro no es posible ahora mismo…"]
    CAN -->|"sí"| CREATE["Cuenta creada,<br>en espera"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class NOREG no
    class ACTIVE ok
```

**Después, el correo de verificación:**

```mermaid
---
config:
  layout: elk
---
flowchart TD
    CREATE["Cuenta creada, en espera"] --> LIM{"¿Contador por dirección o<br>límite por hora de la instancia llenos?"}
    LIM -->|"sí"| HELD["Página: Inténtalo de nuevo en<br>unos N minutos"]
    LIM -->|"no"| TEXT["Página: Cuenta creada.<br>Te estamos enviando…"]
    TEXT --> BOX{"Después de la respuesta:<br>¿3 por hora por bandeja de entrada, error SMTP,<br>correo roto?"}
    BOX -->|"retenido"| LOG["Solo en el registro:<br>no enviado"]
    BOX -->|"reinicio"| NOLINE["Sin correo,<br>sin línea"]
    BOX -->|"sale"| MAIL["Correo con el enlace:<br>24 horas, una vez"]
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class MAIL ok
```

**Por último, el clic en el enlace:**

```mermaid
flowchart TD
    MAIL["Enlace en el correo"] --> OPEN["Página con el botón<br>Confirmar mi dirección de correo electrónico"]
    OPEN -->|"solo abierto, sin clic"| NOTHING["Nada:<br>el enlace sigue válido"]
    OPEN -->|"clic"| DONE["Cuenta activa: página<br>de inicio de sesión, con una confirmación"]
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class DONE ok
```

**Quién espera:** todas las cuentas creadas desde la página de registro mientras el interruptor está activado, incluidas las abiertas con una invitación.

Nunca esperan:

- la primera cuenta de una instancia nueva, su administrador;
- el administrador que LibreFolio crea a partir de `LIBREFOLIO_ADMIN_EMAIL`, activado por su enlace de configuración;
- las cuentas creadas con `user create` en la [línea de comandos](../cli_tools/index.md);
- las cuentas que ya existen.

**Los textos de la página de inicio de sesión** justo después del registro:

| Caso | Texto |
| --- | --- |
| El correo puede salir | *Cuenta creada. Te estamos enviando un correo con un enlace para activarla: ábrelo en un plazo de 24 horas y luego inicia sesión. ¿No hay correo tras unos minutos? Revisa la carpeta de spam y luego inicia sesión con tu nombre de usuario y contraseña: se te ofrecerá un enlace nuevo.* |
| La dirección del cliente ya había usado los correos correspondientes a `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` registros (20 de forma predeterminada) en la última hora, o el límite por hora de la instancia está agotado | *Cuenta creada. Correo de activación bloqueado por demasiados intentos: vuelve a intentarlo en unos N minutos introduciendo tu usuario y contraseña en la página de inicio de sesión para recibir uno nuevo.* |

- N es exacto: el tiempo hasta que ambos contadores admitan un correo nuevo ([Límites en los correos de activación y restablecimiento de contraseña](activation_limits.md#activation-limits)).
- Detrás de un proxy inverso en el que LibreFolio no confía, en una dirección local (la configuración habitual de Docker), no se cuenta nada por dirección, así que el segundo texto nunca aparece ([Contraseñas olvidadas](forgot_password.md#forgot-password)).
- *Te estamos enviando un correo* significa que el correo está en cola, no que se haya entregado: sale después de la respuesta, y aun así puede no salir ([Límites de los correos de verificación](verification_limits.md#verification-limits)).

**El correo**, *Confirma tu dirección de correo electrónico*, está en el **Idioma predeterminado** de la instancia: una cuenta nueva todavía no tiene un idioma propio.
Su enlace empieza por `LIBREFOLIO_PUBLIC_URL` ([Correos electrónicos con un enlace](public_url.md#public-url)).

!!! info "🔍 Por qué hace falta un clic"

    Los filtros de correo que analizan enlaces, como Microsoft Defender Safe Links, abren los enlaces de un mensaje en un
    navegador que ejecuta scripts: si bastara con abrirlo, el filtro activaría la cuenta en lugar de su propietario.

    Esa apertura no gasta nada; el enlace sigue siendo válido para su propietario.
    Quien abre un enlace sin haberse registrado solo tiene que cerrar la página.

**Hasta que se confirme la dirección**, la cuenta no puede iniciar sesión, pero puede pedir un enlace nuevo:

```mermaid
flowchart TD
    LOGIN["Inicio de sesión con nombre de usuario<br>y contraseña"] --> PW{"¿Contraseña?"}
    PW -->|"incorrecta"| REF["El rechazo habitual del inicio de sesión:<br>nadie obtiene más información"]
    PW -->|"correcta"| MSG["Dirección aún no verificada:<br>se ofrece Enviar el enlace de nuevo"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    class REF no
```

**Enviar el enlace de nuevo**, las primeras comprobaciones:

```mermaid
---
config:
  layout: elk
---
flowchart TD
    RS["Enviar el enlace de nuevo:<br>nombre de usuario y contraseña"] --> L1{"¿Contador por<br>dirección lleno?"}
    L1 -->|"sí"| W["Rechazado: la página dice<br>en cuántos minutos reintentar"]
    L1 -->|"no"| L2{"¿Límite de contraseñas<br>incorrectas alcanzado?"}
    L2 -->|"sí"| W
    L2 -->|"no"| PW2{"¿Contraseña correcta?"}
    PW2 -->|"no"| REF["El rechazo habitual<br>del inicio de sesión"]
    PW2 -->|"sí"| GO["Comprobaciones sobre la cuenta<br>(diagrama de abajo)"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    class W,REF no
```

**Con la contraseña correcta**, las comprobaciones sobre la cuenta:

```mermaid
---
config:
  layout: elk
---
flowchart TD
    GO["Contraseña correcta"] --> L3{"Por cuenta: ¿1 cada 5 minutos<br>y 3 por hora superados?"}
    L3 -->|"no"| L4{"Bandeja de entrada: ¿3 por hora<br>superados?"}
    L4 -->|"no"| L5{"¿Límite por hora de<br>la instancia agotado?"}
    L3 -->|"sí"| W["Rechazado: la página dice<br>en cuántos minutos reintentar"]
    L4 -->|"sí"| W
    L5 -->|"sí"| W
    L5 -->|"no"| L6{"¿Enlace caducado y<br>sin lugar libre?"}
    L6 -->|"sí"| ASK["Se le dice al propietario<br>que te lo pida"]
    L6 -->|"no"| NEW["Enlace nuevo: los anteriores<br>dejan de funcionar"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class W,ASK no
    class NEW ok
```

Lo que ve la persona, paso a paso: *Si LibreFolio te pide que confirmes tu correo electrónico* en [Primeros pasos](../../user/getting-started/index.md).

---

## 🔀 Activarlo y desactivarlo {: #verification-switch }

```mermaid
---
config:
  layout: elk
---
flowchart TD
    OFF["Desactivado"] -->|"activar: solo si puede salir<br>un correo con un enlace"| ON["Activado"]
    ON -->|"desactivar: siempre funciona"| OFF
    ON -->|"el correo deja de funcionar"| BROKEN["Activado, no sale ningún correo:<br>nadie puede registrarse"]
    BROKEN -->|"arreglar el correo"| ON
    BROKEN -->|"desactivar"| OFF
```

«Un correo con un enlace puede salir» = correo electrónico **Listo** ([Configuración › Administración › Correo electrónico](../email/email_tab.md#email-tab)) y una `LIBREFOLIO_PUBLIC_URL` utilizable ([Correos electrónicos con un enlace](public_url.md#public-url)).

| Paso | Qué dice LibreFolio |
| --- | --- |
| Activarlo, pero no puede salir ningún correo con un enlace | El interruptor está atenuado, con la indicación: *Necesita que salga un correo con un enlace: configura primero SMTP y LIBREFOLIO_PUBLIC_URL (Configuración › Administración › Correo electrónico).* |
| Eso cambia entre abrir la pestaña y guardar | Se rechaza el guardado y no se almacena nada de él: *La verificación de correo electrónico necesita que salga un correo con un enlace, y ahora no puede salir ninguno: revisa Configuración › Administración › Correo electrónico.* |
| Activado: guardar el resto de la configuración | Siempre funciona, incluso cuando el correo electrónico ha dejado de funcionar desde entonces. |
| Desactivarlo | Las cuentas que ya están esperando siguen esperando: sus enlaces siguen funcionando, y **Enviar el enlace de nuevo** también. Para dejar entrar a una de inmediato, actívala ([Cuentas en espera](verification_waiting.md#verification-waiting)). |
| El correo electrónico deja de funcionar mientras está activado (el servidor o una variable falla) | Ya nadie puede registrarse, ni siquiera con una invitación, que sigue siendo válida; no se crea ninguna cuenta. Más abajo, tras la tabla. |

Cuando el correo electrónico deja de funcionar mientras el interruptor está activado:

- la página de registro dice: *El registro no es posible ahora mismo: esta instancia no puede enviar el correo de verificación.
  Inténtalo más tarde o pide a su administrador.* Solo se deja pasar la primera cuenta de una instancia nueva;
- **Enviar el enlace de nuevo** falla de la misma manera;
- arregla el correo electrónico ([Cuando no funciona](../email_troubleshooting/index.md#troubleshooting)) o desactiva el interruptor.
