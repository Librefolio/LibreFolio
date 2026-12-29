# 🧩 Tu proxy, paso a paso {: #per-proxy }

=== "Nginx"

    1. **En el archivo de configuración de Nginx, en el bloque `location` que pasa las solicitudes a LibreFolio**, añade:

        ```nginx
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        ```

        LibreFolio sabe que el navegador usa HTTPS y obtiene la dirección del visitante.

        En el mismo bloque, añade también:

        ```nginx
        proxy_read_timeout 150s;
        ```

        Nginx cierra, de forma predeterminada, una conexión que pasa 60 s en silencio. Un cálculo del Portfolio
        rebalancer envía una línea en cada uno de sus pasos, como mucho a medio minuto de distancia, y dura como máximo
        136 s en un servidor con una CPU: 150 s son un margen, así que el proxy nunca lo corta. Una exportación
        IA que espera su turno puede pasar hasta 90 s en silencio.

    2. **En el `.env` de LibreFolio**, incluye Nginx tal como lo ve LibreFolio (con Docker: su contenedor o su
       red de Docker):

        ```bash
        FORWARDED_ALLOW_IPS=172.18.0.0/16
        ```

        Alternativa con una cabecera de Nginx, solo si todas las solicitudes pasan por Nginx ([la advertencia sobre la dirección del visitante](visitor_address.md#client-address)):
        en el bloque `location` añade `proxy_set_header X-Real-IP $remote_addr;`, en `.env`
        `LIBREFOLIO_CLIENT_IP_HEADER=X-Real-IP`.

    3. Reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.
       Luego cierra sesión y vuelve a iniciarla: la cookie de sesión es `Secure`.

=== "Caddy"

    No hay nada que añadir a la configuración de Caddy: envía ambas cabeceras por su cuenta.

    1. **En el `.env` de LibreFolio**, incluye Caddy tal como lo ve LibreFolio ([valor](visitor_address.md#client-address); con
       Docker, su red de Docker):

        ```bash
        FORWARDED_ALLOW_IPS=172.18.0.0/16
        ```

    2. Reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.

=== "Traefik"

    No hay nada que añadir a la configuración de Traefik: envía ambas cabeceras por su cuenta.

    1. **En el `.env` de LibreFolio**, incluye Traefik tal como lo ve LibreFolio ([valor](visitor_address.md#client-address); con
       Docker, su red de Docker):

        ```bash
        FORWARDED_ALLOW_IPS=172.18.0.0/16
        ```

    2. Reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.

=== "Tailscale Serve/Funnel"

    No hay nada que añadir a la configuración de Tailscale: Serve y Funnel escriben `X-Forwarded-For` por su cuenta, en
    lugar de cualquier cabecera enviada por el visitante (la dirección de Tailscale del dispositivo, `100.x.y.z`; a través de
    Funnel, la dirección del visitante en internet).

    Por HTTPS (el modo predeterminado de Serve, el único de Funnel) también
    `X-Forwarded-Proto: https`. Con `tailscale serve --http=…` ninguna de las dos, con razón: el navegador también está en
    HTTP sin cifrar.

    | LibreFolio instalado | Qué hacer |
    | --- | --- |
    | En el host, sin Docker, con `tailscale serve` o `tailscale funnel` en el mismo servidor | Nada: las solicitudes proceden de `127.0.0.1`, en el que uvicorn confía por defecto. |
    | Con la imagen de Docker | Sigue [Tailscale Serve y Funnel con Docker](tailscale_docker.md#tailscale). |

=== "Fly.io"

    El proxy de Fly escribe la dirección del visitante en `Fly-Client-IP`: no hay nada que configurar en el lado de Fly.

    1. **En el `.env` de LibreFolio, o en el entorno del contenedor**, solo si todas las solicitudes pasan por el proxy de Fly
       ([la advertencia sobre la dirección del visitante](visitor_address.md#client-address)):

        ```bash
        LIBREFOLIO_CLIENT_IP_HEADER=Fly-Client-IP
        ```

    2. Reinicia LibreFolio.

    Si hay otro proxy delante de Fly.io, como Cloudflare: `Fly-Client-IP` contiene la dirección de ese proxy, no la del
    visitante.

---

## 🔒 Mantén el navegador en HTTPS (HSTS) {: #hsts }

La cabecera `Strict-Transport-Security` le dice al navegador que use solo HTTPS para tu nombre de host.
LibreFolio no la envía: ponla en el proxy que termina el HTTPS. Lo recomendamos.

1. Comprueba que LibreFolio ya funciona por HTTPS.
2. Añade la cabecera con un valor corto para probar, `max-age=300` (cinco minutos).
3. Cuando todo vaya bien, súbelo a `max-age=31536000` (un año). No añadas `includeSubDomains` ni `preload`.

!!! warning "Vale para el nombre de host, no para un puerto o un servicio"

    El navegador fuerza HTTPS en todo lo que hay bajo ese nombre: cualquier otro servicio ofrecido allí por HTTP simple,
    y el propio `http://<name>:6040`, dejan de responder. No vale para una dirección IP sin nombre.

    El navegador recuerda la cabecera durante `max-age`. Para deshacerlo, sirve `max-age=0` por HTTPS hasta que los
    navegadores hayan vuelto a visitar el sitio.

Las líneas de abajo llevan el valor de un año.

=== "Nginx"

    **En el bloque `server` HTTPS** del archivo de configuración de Nginx, añade:

    ```nginx
    add_header Strict-Transport-Security "max-age=31536000" always;
    ```

    Un `add_header` dentro de un bloque `location` sustituye a los heredados de `server`. Si tu bloque `location`
    tiene uno, repite esta línea allí.

=== "Caddy"

    **En el bloque del sitio de LibreFolio** del `Caddyfile`, añade:

    ```caddy
    header Strict-Transport-Security "max-age=31536000"
    ```

=== "Traefik"

    **En las etiquetas Docker de LibreFolio**, crea un middleware de cabeceras y asócialo al router de LibreFolio:

    ```yaml
    labels:
      - "traefik.http.middlewares.librefolio-hsts.headers.stsSeconds=31536000"
      - "traefik.http.routers.librefolio.middlewares=librefolio-hsts"
    ```

    Sustituye `librefolio` en la segunda línea por el nombre de tu router. Si el router ya tiene middlewares, enuméralos
    todos ahí, separados por comas.

    Prueba primero `stsSeconds=300`. La documentación de Traefik no dice cómo enviar `max-age=0`: para deshacerlo, cuenta
    con esperar a que caduque el `max-age` que los navegadores ya tienen.

=== "Tailscale Serve/Funnel"

    La documentación de Tailscale no ofrece ningún ajuste para las cabeceras de respuesta: aquí no hay nada que configurar.

=== "Fly.io"

    **En `fly.toml`**, añade:

    ```toml
    [http_service.http_options.response.headers]
      Strict-Transport-Security = "max-age=31536000"
    ```
