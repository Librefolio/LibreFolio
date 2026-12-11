# 🚀 3. Iniciar y aprobar Funnel {: #3-startup-and-approval }

1. **En el servidor, en la carpeta del `docker-compose.yml`**: inicia el stack, servicio y sidecar juntos.

    ```bash
    docker compose up -d
    ```

2. **En el log del contenedor de Tailscale**: en el primer inicio, aparece el enlace de aprobación del nuevo nodo.

    ```bash
    docker logs -f tailscale-librefolio
    ```

    ```text
    Funnel is enabled, but the list of allowed nodes in the tailnet policy file does not include the one you are using.
    To give access to this node you can edit the tailnet policy file, or visit:

             https://login.tailscale.com/f/funnel?node=nsKGo6k9ZF11CNTRL
    ```

3. **En el navegador**: abre el enlace, inicia sesión en Tailscale y aprueba la activación de Funnel. Justo después, el log confirma la URL pública y el proxy local:

    ```text
    Available on the internet:

    https://librefolio.yourtailnet.ts.net/
    |-- proxy http://127.0.0.1:6040

    Press Ctrl+C to exit.
    ```

4. **Desde una red externa**: espera unos minutos a que se propaguen los registros de MagicDNS y luego abre la URL.

Resultado: el servicio está en línea. Nada que configurar en LibreFolio: Funnel envía `X-Forwarded-Proto: https` y socat lo transmite, así que la [cookie de sesión](../../configuration/sessions.md#session-cookie-secure) es `Secure` con el valor predeterminado `SESSION_COOKIE_SECURE=auto` (consulta el Nivel 3, Paso 1).

Para comprobar el resultado: [Comprobación de la seguridad de la conexión](../../connection_checks.md#checklist).

??? question "🛠️ El contenedor se reinicia en bucle o está marcado como unhealthy"

    Un problema persistente es un contenedor que se reinicia continuamente (Docker, Portainer o CasaOS también pueden marcarlo como *unhealthy*), no uno que parece "en ejecución" pero no funciona.
    **En el log**, `docker logs tailscale-librefolio`: antes de cada reinicio, el script imprime qué ha fallado, normalmente seguido de `Exiting so Docker restarts the container.` Las causas más habituales:

    * **Un flag de `TS_EXTRA_ARGS` no tiene valor.** Esta variable opcional (no está en el compose del [paso 2](compose.md#step-2-configure-docker-compose)) pasa flags adicionales a `tailscale up`, separados por espacios. Escribe cada valor como `--flag=value` o `--flag value`: `--advertise-tags=tag:container` y `--advertise-tags tag:container` funcionan ambos.

        Un flag sin valor hace que `tailscale up` falle. El motivo está en la línea justo después de `Running 'tailscale up'`, encima del texto de ayuda que empieza por `USAGE` (por ejemplo `flag needs an argument: -advertise-tags`), seguido de `failed to auth tailscale: … tailscale up failed: exit status 2` y `containerboot exited before Tailscale was running.`
    * **Un panel de administración truncó el valor.** El editor de variables de entorno de CasaOS (y de paneles similares) trunca un valor en su segundo `=`: `TS_EXTRA_ARGS=--advertise-tags=tag:container` pasa a ser `--advertise-tags`, que falla como arriba. En estos paneles, escribe los flags con un espacio: `--advertise-tags tag:container`.
    * **Falta una variable obligatoria**: el script se detiene de inmediato con `HOST_IP is not set` (o el mismo mensaje para `HOST_PORT` o `TAILSCALE_FUNNEL_PORT`).
    * **Sin internet al arrancar**: el contenedor se reinicia hasta que Tailscale se inicia, y luego funciona con normalidad. Es lo esperado.
    * **Inicio muy lento**: el log muestra `Tailscale is not running after 180s.`; aumenta `STARTUP_TIMEOUT`.
    * **Unhealthy, pero sin reiniciarse**: no hay una respuesta correcta de `/healthz`. Si acabas de añadirla, comprueba que `TS_ENABLE_HEALTH_CHECK=true` esté establecido y que la URL de la prueba `healthcheck` coincida con `TS_LOCAL_ADDR_PORT`; de lo contrario, el nodo no tiene una IP de Tailscale en este momento.

    Para rastrear cada comando del script: **en el `docker-compose.yml`**, añade `DEBUG=1` a la sección `environment`, vuelve a crear el contenedor y lee de nuevo el log.

Como su clave de autenticación lleva una etiqueta, Tailscale desactiva de forma predeterminada la caducidad de la clave del contenedor. Con una clave sin etiqueta, desactívala como para el servidor (consejo al final del [Paso 0](../../service_exposure.md)).

<nav class="lf-step-nav" markdown>
[← 2. Configurar Docker Compose](compose.md){ .lf-step-nav__prev }
[Comprobación de la seguridad de la conexión →](../../connection_checks.md){ .lf-step-nav__next }
</nav>
