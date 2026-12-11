# 🐳 Tailscale Serve y Funnel con Docker {: #tailscale }

Las dos configuraciones de Tailscale de [Exponer de forma segura](../service_exposure.md) llegan al contenedor de LibreFolio
a través de Docker, así que sus solicitudes proceden de la puerta de enlace de la red de Docker del contenedor, como
`172.28.0.1`, en la que uvicorn no confía ([Cuando LibreFolio no confía en tu proxy](untrusted_proxy.md#untrusted-proxy)):

- **En el servidor**: `tailscale serve --bg 6040` (la dirección HTTPS del Nivel 1) o `tailscale funnel --bg 6040`
  (Nivel 3) pasa las solicitudes a `http://127.0.0.1:6040`, y el proxy de Docker se las entrega al contenedor.
- **En los [contenedores sidecar](../service_exposure_funnel/multi_funnel/index.md#level-4-multi-funnel-with-docker-sidecars)** (Nivel 4): socat
  las pasa a la dirección LAN del servidor y al puerto publicado de LibreFolio.

**Procedimiento**, **en el servidor, desde un terminal, en la carpeta que contiene `docker-compose.yml` y `.env`**:

1. **Busca la puerta de enlace** de la red de Docker de LibreFolio:

    ```bash
    docker inspect --format '{{range .NetworkSettings.Networks}}{{.Gateway}}{{end}}' librefolio
    ```

    Imprime una dirección como `172.28.0.1`. `librefolio` es el nombre que `docker-compose.yml` da al contenedor
    (`container_name`).

    ??? tip "🔎 Alternativamente, con `docker network inspect`"

        `docker network ls` lista las redes; la propia de un proyecto de Compose es `<project>_default`.
        `docker network inspect <network>` muestra la misma puerta de enlace en `IPAM` → `Config` → `Gateway`, junto a la
        `Subnet` de la red.

2. **Comprueba que las solicitudes de Tailscale proceden de la puerta de enlace.** Abre LibreFolio en su dirección de Tailscale y
   luego lee las últimas líneas de su registro:

    ```bash
    docker compose logs --tail 20 librefolio
    ```

    uvicorn registra cada solicitud en una línea ([cómo leerla](visitor_address.md#address-path)). A través de Tailscale,
    la dirección es la de la puerta de enlace:

    ```text
    172.28.0.1:<port> - "GET … HTTP/1.1" 200 OK
    ```

3. **En el `.env` de LibreFolio**, incluye la puerta de enlace en `FORWARDED_ALLOW_IPS`, con tu propio valor:

    ```bash
    FORWARDED_ALLOW_IPS=172.28.0.1
    ```

    Si `.env` ya establece la variable, para otro proxy, añade la puerta de enlace al final de su lista, tras una
    coma.

    Por ejemplo, con otro proxy en la red `172.18.0.0/16` y la puerta de enlace de Tailscale:

    ```bash
    FORWARDED_ALLOW_IPS=172.18.0.0/16,172.28.0.1
    ```

4. **Reinicia LibreFolio**, para que su contenedor reciba el nuevo entorno:

    ```bash
    docker compose up -d
    ```

5. **Comprueba.** Abre de nuevo LibreFolio en su dirección de Tailscale y lee el registro como en el paso 2:

    ```bash
    docker compose logs --tail 20 librefolio
    ```

    Las líneas de tus solicitudes muestran ahora la dirección del dispositivo (a través de Funnel, la dirección pública
    del visitante), seguida del puerto `0`:

    ```text
    100.x.y.z:0 - "GET … HTTP/1.1" 200 OK
    ```

    La advertencia de `platform.client_address` deja de repetirse; pero tras el reinicio dice `ok` en cualquier caso, así que
    la línea del registro es la prueba real.

**Qué valor poner en `FORWARDED_ALLOW_IPS`.**

| Valor | Ventajas | Inconvenientes |
| --- | --- | --- |
| La puerta de enlace exacta, como `172.28.0.1` | La opción más estrecha. | Compose puede dar a la red otra subred cuando la crea de nuevo (`docker compose down`, luego `docker compose up -d`): vuelve a comprobar la puerta de enlace tras un cambio así. |
| `172.16.0.0/12` | Sobrevive a ese cambio: cubre todas las redes de Docker de `172.16` a `172.31`. | Confía en todas las redes de Docker del servidor. No cubre las redes `192.168.x.x` que Docker reparte cuando aquellas se agotan. |

!!! warning "⚠️ La puerta de enlace no es solo Tailscale"

    Es también la dirección de toda conexión hecha en el propio servidor a través del puerto publicado, y de los
    visitantes IPv6 que el proxy de Docker reenvía ([Límites](../connection_checks.md#limits)).
    Confiar en ella les permite elegir la dirección que cuentan los límites.

    ¿Accedes a LibreFolio **solo** a través de `tailscale serve` o `tailscale funnel` en el servidor?
    Publica el puerto solo en el loopback, para que nada fuera del servidor pueda alcanzarlo.
    **En `docker-compose.yml`, bajo `ports:`**, cambia:

    ```yaml
    - "${PORT:-6040}:6040"
    ```

    por:

    ```yaml
    - "127.0.0.1:${PORT:-6040}:6040"
    ```

    Luego ejecuta `docker compose up -d`.

    No con el Nivel 4, ni con las direcciones HTTP sin cifrar de los Niveles 1 y 2: llegan al puerto a través de
    la dirección LAN o de Tailscale del servidor.
