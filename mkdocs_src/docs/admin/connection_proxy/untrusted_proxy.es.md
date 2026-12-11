# 🕵️ Cuando LibreFolio no confía en tu proxy {: #untrusted-proxy }

Ocurre cuando el proxy está en una **dirección local** (`loopback`, `lan` o `vpn` en
[La vista del servidor](../connection_checks.md#server-view), como `172.18.0.2` en una red de Docker) y LibreFolio no
averigua la dirección del visitante ni mediante `FORWARDED_ALLOW_IPS` ni mediante `LIBREFOLIO_CLIENT_IP_HEADER`.

No puede distinguir a los visitantes que hay detrás del proxy: los límites por dirección del visitante dejan fuera esas
solicitudes, para que un solo visitante no pueda bloquear a todos; los límites por cuenta o por dirección de correo siguen
contándolas.

**Cómo te das cuenta**

- **En el registro**, una advertencia por proceso del servidor, la primera vez que una solicitud así alcanza un límite
  por dirección del visitante:

    ```text
    Requests come through a reverse proxy that LibreFolio does not trust: the limits per client address skip them. List the proxy in FORWARDED_ALLOW_IPS, or name the header it sets in LIBREFOLIO_CLIENT_IP_HEADER
    ```

    Con los nombres de las cabeceras en `headers`, como `X-Forwarded-For, X-Real-IP`; nunca una dirección.

- **En las comprobaciones de seguridad**, como una advertencia de `platform.client_address`.
  La comprobación indica lo que el servidor ha encontrado desde su último inicio: tras un reinicio dice `ok` hasta que vuelve
  a llegar una solicitud así. Por eso nunca aparece entre las
  [comprobaciones de inicio](../configuration_security/startup_checks.md#startup-checks).

**Cómo corregirlo.** En el `.env` de LibreFolio, `FORWARDED_ALLOW_IPS` si el proxy reenvía `X-Forwarded-For`,
`LIBREFOLIO_CLIENT_IP_HEADER` si establece una cabecera propia y todas las solicitudes pasan por él: valores y reinicio en
[La dirección del visitante](visitor_address.md#client-address), pasos en [la pestaña de tu proxy](per_proxy.md#per-proxy).

Tailscale Serve o Funnel con la imagen de Docker: [Tailscale Serve y Funnel con Docker](tailscale_docker.md#tailscale).

**¿Ningún proxy tuyo delante de LibreFolio?** Entonces la cabecera de reenvío (`X-Forwarded-For`, `Forwarded` o `X-Real-IP`)
que disparó la advertencia la envió:

- un visitante de tu red o de tu VPN;
- con Docker Desktop expuesto directamente, cualquier visitante;
- cualquier visitante IPv6 que el proxy de Docker reenvíe ([Límites](../connection_checks.md#limits)).

No incluyas nada.

**Cabeceras de reenvío desde una dirección pública.** Solo reciben un `info`:

- en el registro, una vez por proceso del servidor, con `headers` también:

    ```text
    Forwarding headers from a public address were ignored: if a proxy on a public address forwards the requests, list it in FORWARDED_ALLOW_IPS
    ```

- en las comprobaciones de seguridad, donde `platform.client_address` sigue siendo una advertencia si también se encontró un
  proxy como el anterior.

Esas solicitudes siguen contándose con la dirección de la conexión.
Son inofensivas cuando ningún proxy tuyo tiene una dirección pública: un visitante, o un proxy propio suyo, puede añadir
esas cabeceras.
