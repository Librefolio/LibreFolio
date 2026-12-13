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
        135 s en un servidor con una CPU: 150 s son un margen, así que el proxy nunca lo corta.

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
