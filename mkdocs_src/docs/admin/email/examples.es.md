# 💡 Ejemplos por servidor {: #examples }

**En el `.env` de LibreFolio**, en la sección que empieza por `# Email`: el `.env.example` de esta versión
la incluye. Si tu `.env` no tiene esa sección, añade el bloque del ejemplo al final.
Sustituye `smtp.example.com`, las direcciones y la contraseña por los tuyos y, después, reinicia LibreFolio.

=== "Docker Compose + archivo de secretos"

    La contraseña queda fuera de `.env` y fuera del entorno del contenedor, en un secreto de Docker.

    1. **En un archivo junto a `docker-compose.yml`**, como `smtp_password.txt`: guarda la contraseña. Un salto
       de línea al final no cuenta; los espacios sí.
    2. **Desde un terminal**, en la misma carpeta: el contenedor ve el archivo con el propietario y los permisos que tiene
       en el host, así que haz que pueda leerlo el usuario que ejecuta LibreFolio. Con la imagen oficial es `1000:1000`:

        ```bash
        sudo chown 1000:1000 smtp_password.txt
        sudo chmod 600 smtp_password.txt
        ```

        Una imagen que hayas creado tú mismo puede usar otros id: ponlos en el comando `chown`
        ([Docker avanzado](../docker_advanced/index.md)).

    3. **En `docker-compose.yml`**: añade las líneas marcadas y deja el resto del servicio tal como está. Si el
       archivo ya tiene listas `secrets:`, como el ejemplo de `JWT_SECRET_FILE` de [Secretos](../configuration_secrets/secrets.md#secrets),
       añade las nuevas líneas a esas listas:

        ```yaml
        services:
          librefolio:
            secrets:                         # added
              - smtp_password                # added
        secrets:                             # added
          smtp_password:                     # added
            file: ./smtp_password.txt        # added
        ```

    4. **En `.env`**: añade las variables. Si hay una línea `LIBREFOLIO_SMTP_PASSWORD` con un valor, elimínala:
       ganaría al archivo.

        ```env
        LIBREFOLIO_SMTP_HOST=smtp.example.com
        LIBREFOLIO_SMTP_USER=noreply@example.com
        LIBREFOLIO_SMTP_PASSWORD_FILE=/run/secrets/smtp_password
        LIBREFOLIO_SMTP_FROM=LibreFolio <noreply@example.com>
        ```

        Sin `LIBREFOLIO_SMTP_TLS` y sin puerto: `starttls` en el puerto 587 es lo predeterminado.

    5. **Desde un terminal**: ejecuta `docker compose up -d`. El estado en
       [Configuración › Administración › Correo](email_tab.md#email-tab) indica **Listo**.

=== "Proveedor de correo"

    Tu cuenta en el servidor SMTP de un proveedor de correo.

    1. **En `.env`**, sección `# Email`:

        ```env
        LIBREFOLIO_SMTP_HOST=smtp.example.com
        LIBREFOLIO_SMTP_USER=you@example.com
        LIBREFOLIO_SMTP_PASSWORD=your-app-password
        LIBREFOLIO_SMTP_FROM=LibreFolio <you@example.com>
        ```

        - Eso es `starttls` en el puerto 587, los valores predeterminados. Si el proveedor indica el puerto 465, añade
          `LIBREFOLIO_SMTP_TLS=tls`: el puerto se ajusta en consecuencia.
        - Usa una **contraseña de aplicación**, no la contraseña con la que inicias sesión: el proveedor la crea para una sola
          aplicación y puedes revocarla sin tocar tu cuenta.
        - Las páginas de ayuda del proveedor indican el nombre del servidor, el puerto y el cifrado, y qué direcciones
          de remitente puede usar tu cuenta.
        - Mejor aún, guarda la contraseña en un archivo, como en la pestaña de Docker Compose.

    2. Reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`. El estado en
       [Configuración › Administración › Correo](email_tab.md#email-tab) indica **Listo**.

=== "Gmail"

    Tu cuenta de Gmail, o una de Google Workspace, a través del servidor SMTP de Gmail. LibreFolio inicia sesión solo con
    un usuario y una contraseña, no con «Iniciar sesión con Google»: necesitas una **contraseña de aplicación**, no la contraseña de tu
    Cuenta de Google.

    1. **En tu Cuenta de Google**: activa la **Verificación en dos pasos**, si aún no está activada. Las contraseñas de aplicación
       solo existen con ella.
    2. **En [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)**: crea una contraseña de
       aplicación, con un nombre como `LibreFolio`. Google la muestra como un código de 16 caracteres, en cuatro grupos
       de cuatro: cópiala.

       Si la página no ofrece ninguna forma de crear una,
       [la página de ayuda de Google](https://support.google.com/accounts/answer/185833) explica por qué. Una cuenta de trabajo o
       del centro educativo puede necesitar a su administrador.
    3. **En `.env`**, sección **Email**, o al final si tu `.env` no la tiene:

        ```env
        # =============================================================================
        # Email config gmail
        # =============================================================================
        LIBREFOLIO_SMTP_HOST=smtp.gmail.com
        LIBREFOLIO_SMTP_USER=you@gmail.com
        LIBREFOLIO_SMTP_PASSWORD=abcdefghijklmnop
        LIBREFOLIO_SMTP_FROM=LibreFolio <you@gmail.com>
        ```

        - `you@gmail.com` representa tu dirección completa de Gmail, o la de trabajo con Google Workspace.
        - `abcdefghijklmnop` representa la contraseña de aplicación: sus 16 caracteres **sin los espacios**, porque LibreFolio
          usa la contraseña exactamente tal como se escribe, incluidos los espacios. Mejor aún, guárdala en un archivo
          de contraseña, como en la pestaña de Docker Compose, también sin los espacios.
        - **Los espacios valen en el remitente, no en la contraseña.**
        - El remitente es la misma dirección, con un nombre delante o sin él. Gmail solo envía desde tu dirección, o
          desde una que hayas añadido y confirmado en **Enviar correo como** en la configuración de Gmail.
        - Sin `LIBREFOLIO_SMTP_TLS` y sin puerto: `starttls` en el puerto 587 es lo predeterminado y uno de los dos
          modos de Gmail. Para el otro, el puerto 465, añade `LIBREFOLIO_SMTP_TLS=tls`: el puerto se ajusta en consecuencia.

    4. Reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.
    5. **En LibreFolio**, **Configuración › Administración › Correo**: el estado indica **Listo**. Haz clic en
       **Enviar un correo de prueba**: se envía a la dirección de tu cuenta ([El correo de prueba](email_tab.md#test-email)).

    Para que siga funcionando:

    - Una cuenta personal de Gmail envía unos 500 correos al día: superado ese límite, Gmail se niega a enviar durante un período de 1 a 24
      horas. Una cuenta de Google Workspace tiene 2.000 al día a través de `smtp.gmail.com`. Estos son los
      [límites de Google](https://support.google.com/mail/answer/22839), y Google puede cambiarlos.

      Cuando Gmail
      se niega, el correo de prueba y el registro informan del rechazo ([Errores de envío](../email_troubleshooting/sending.md#sending-errors)).
    - El límite de LibreFolio es de 50 correos por hora de forma predeterminada: hasta 1.200 al día. Para
      mantenerte por debajo del límite personal, **en `.env`** añade `LIBREFOLIO_SMTP_MAX_PER_HOUR=20`, es decir, 480 al
      día, y reinicia. El recuento es por proceso del servidor: [`LIBREFOLIO_SMTP_MAX_PER_HOUR`](../configuration/email.md#librefolio-smtp-max-per-hour).
    - Google revoca las contraseñas de aplicación cuando cambias la contraseña de tu Cuenta de Google: crea una nueva,
      escríbela en lugar de la anterior en `.env` y reinicia. Eliminar la contraseña de aplicación, en la página donde
      la creaste, también impide que LibreFolio envíe.

=== "Relé local"

    Un relé como Postfix, en la misma máquina o en tu red, acepta correo sin inicio de sesión y lo entrega para
    LibreFolio. Tres casos; en cada uno las variables van **en `.env`**, sección `# Email`, y después se reinicia.

    **LibreFolio en el host, el relé en la misma máquina:**

    ```env
    LIBREFOLIO_SMTP_HOST=localhost
    LIBREFOLIO_SMTP_TLS=none
    LIBREFOLIO_SMTP_FROM=LibreFolio <noreply@example.com>
    ```

    **LibreFolio en Docker, el relé en otro contenedor de la misma red de Docker**, aquí un servicio de Compose
    llamado `smtp-relay`:

    ```env
    LIBREFOLIO_SMTP_HOST=smtp-relay
    LIBREFOLIO_SMTP_TLS=none
    LIBREFOLIO_SMTP_FROM=LibreFolio <noreply@example.com>
    ```

    **LibreFolio en Docker, el relé en el host:** dentro de un contenedor, `localhost` es el contenedor, no el host.

    1. **En `docker-compose.yml`**: añade las líneas marcadas.

        ```yaml
        services:
          librefolio:
            extra_hosts:                                # added
              - "host.docker.internal:host-gateway"     # added
        ```

    2. **En `.env`**: `LIBREFOLIO_SMTP_HOST=host.docker.internal`, con `LIBREFOLIO_SMTP_TLS=none` y el remitente
       como arriba.
    3. **En el relé**: haz que acepte correo de la red de Docker (en Postfix: `inet_interfaces` y `mynetworks`).

    En todos los casos:

    - El puerto 25 es el predeterminado con `none`: establece `LIBREFOLIO_SMTP_PORT` solo si el relé escucha en otro.
    - Sin usuario y sin contraseña: un relé sin inicio de sesión no los pide.
    - El relé entrega el correo: se le debe permitir enviar para el dominio de `LIBREFOLIO_SMTP_FROM`.
    - `none` envía en claro: úsalo solo hacia tu propia máquina o tu propia red. Hacia cualquier otro servidor,
      Configuración › Administración › Correo y el registro de inicio muestran una [advertencia](../email_troubleshooting/security.md#security).
