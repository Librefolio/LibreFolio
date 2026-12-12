# 🧭 La dirección del visitante detrás de un proxy

Detrás de un proxy, LibreFolio ve la dirección del proxy hasta que le hablas del proxy: primero lo que le pasa a la dirección por el camino,
luego por qué importa y cómo configurarla.

## 🛤️ Qué le pasa a la dirección del visitante {: #address-path }

```mermaid
flowchart LR
    V["👤 Visitante<br>203.0.113.7"] --> P["🔀 Proxy<br>añade X-Forwarded-For"]
    P -->|"nueva conexión"| U["📊 uvicorn"]
    U -->|"antes"| B["ve el proxy"]
    U -->|"después"| A["ve 203.0.113.7"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class B no
    class A ok
```

El visitante se conecta al proxy. El proxy abre su propia conexión hacia LibreFolio y escribe la dirección del
visitante en `X-Forwarded-For`. uvicorn, el servidor web de LibreFolio, ve llegar la conexión desde el proxy.

**Antes:** uvicorn ignora `X-Forwarded-For`, porque por defecto solo lo cree si llega desde `127.0.0.1`.
Para LibreFolio, todos los visitantes tienen la dirección del proxy.

**Después:** la dirección del proxy está en `FORWARDED_ALLOW_IPS`. Cuando una conexión llega desde ahí, uvicorn lee
`X-Forwarded-For` y usa esa dirección como la del visitante.

**Un proxy con una cabecera propia**, como Fly.io con `Fly-Client-IP`: uvicorn no la lee.
La lee LibreFolio, cuando `LIBREFOLIO_CLIENT_IP_HEADER` la nombra.

**Por qué importa:** los límites de inicios de sesión fallidos y de correos cuentan por dirección ([sección siguiente](#client-address)).

**Leer el registro.** uvicorn escribe una línea por solicitud, que empieza con la dirección que ve:

| Línea del registro | Qué significa |
| --- | --- |
| `172.18.0.2:51234 - "GET … HTTP/1.1" 200 OK` | Antes: la dirección del proxy, con el puerto de su conexión. |
| `203.0.113.7:0 - "GET … HTTP/1.1" 200 OK` | Después: la dirección del visitante. El puerto es `0` porque la cabecera solo lleva la dirección. |
| `127.0.0.1:<port> - "GET /api/v1/system/health HTTP/1.1" 200 OK` | La comprobación de estado de Docker, hecha dentro del contenedor: déjala de lado. |

Con `LIBREFOLIO_CLIENT_IP_HEADER` el registro no cambia: uvicorn sigue escribiendo la dirección del proxy.
Solo los límites de LibreFolio usan la cabecera.

---

## 🧭 La dirección del visitante {: #client-address }

LibreFolio limita algunas solicitudes por dirección del visitante:

- los inicios de sesión fallidos ([Inicios de sesión fallidos](../configuration_accounts/login_limit.md#login-limit));
- los correos de registro, **Enviar el enlace de nuevo** y las contraseñas olvidadas ([Correo electrónico](../email/index.md)).

Detrás de un proxy inverso las conexiones proceden del proxy: si LibreFolio no averigua la dirección de cada
visitante, todos comparten la del proxy y un único recuento:

- **Proxy en una dirección pública**: 50 inicios de sesión fallidos a través del proxy, de cualquiera, harían rechazar
  todo intento de inicio de sesión por ese camino, incluso con la contraseña correcta, durante hasta 15 minutos.
- **Proxy en una dirección local**, como un contenedor de proxy delante de la imagen de Docker: LibreFolio, en cambio,
  deja esos inicios de sesión fuera del recuento por dirección y los cuenta solo por nombre de usuario o dirección de correo, un único recuento para todos los que están detrás del proxy
  ([Cuando LibreFolio no confía en tu proxy](untrusted_proxy.md#untrusted-proxy)).

Haz que LibreFolio averigüe la dirección de cada visitante **en el `.env` de LibreFolio** (o en el
entorno del contenedor), con una de estas dos variables:

| Variable | Cuándo | Valor |
| --- | --- | --- |
| `FORWARDED_ALLOW_IPS` | El proxy reenvía la dirección del visitante en `X-Forwarded-For`: uvicorn, el servidor web de LibreFolio, solo la lee de las conexiones que proceden de una dirección que figure aquí (`127.0.0.1` si no se establece). | La dirección del proxy **tal como la ve LibreFolio**, o su red. Con Docker: la dirección del contenedor del proxy o de su red de Docker, como `172.18.0.0/16` (`docker network inspect`, con el nombre de la red, muestra ambas). Guía: [Contraseñas olvidadas](../email_flows/forgot_password.md#forgot-password). |
| `LIBREFOLIO_CLIENT_IP_HEADER` | El proxy escribe la dirección del visitante en una cabecera propia. | El nombre de esa cabecera: `Fly-Client-IP` (Fly.io), `X-Real-IP` (Nginx). |

Tras cada cambio en `.env`, reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.
En el host, reinicia `./dev.py server`. LibreFolio lee la variable una vez por proceso del servidor.

!!! warning "⚠️ Confía solo en direcciones que use únicamente tu proxy"

    En `FORWARDED_ALLOW_IPS`, una red entera incluye su puerta de enlace, que es también la dirección de las conexiones
    hechas en el propio servidor ([Tailscale con Docker](tailscale_docker.md#tailscale)).

!!! warning "🚧 Solo cuando todas las solicitudes pasan por el proxy"

    LibreFolio cree la cabecera de `LIBREFOLIO_CLIENT_IP_HEADER`, la envíe quien la envíe.
    Establece la variable solo si tus visitantes llegan a LibreFolio únicamente a través de ese proxy.
    Quien llegue a él directamente, por su puerto (`PORT`, 6040 por defecto) o por cualquier otro
    camino, puede enviar la cabecera y elegir cualquier dirección: para eludir los límites o para agotar el de
    otra persona.

??? note "📏 Reglas de `LIBREFOLIO_CLIENT_IP_HEADER`"

    - **Una dirección, escrita por el propio proxy.** Nunca un valor que el proxy reenvíe del visitante.
    - **`X-Forwarded-For` y `Forwarded` se rechazan**: contienen una lista cuya primera dirección elige el
      visitante. Para `X-Forwarded-For`, incluye tu proxy en `FORWARDED_ALLOW_IPS`.
    - **Un valor incorrecto impide que el servidor arranque**, con un error que nombra la variable.
      Incorrecto: una de esas dos cabeceras, o un valor que no es el nombre de una cabecera (un espacio, un `:`).
      Las mayúsculas y los espacios alrededor del nombre no importan. Un valor vacío equivale a no establecerlo.
    - **Solicitud sin la cabecera** → se cuenta con la dirección de la conexión.
    - **Cabecera que LibreFolio no puede usar** → se cuenta con la dirección de la conexión.
      Inutilizable: la solicitud la lleva dos veces, o contiene una lista, una dirección con puerto o
      cualquier cosa que no sea una única dirección IP. El registro tiene una advertencia por proceso del servidor:

        ```text
        Client address header unusable: using the connection's address
        ```

        Con el nombre de la cabecera en `header`, cuántas veces la llevó la solicitud en `lines` y la longitud total
        de esas líneas en `length`; nunca el valor en sí. Comprueba cómo establece la cabecera tu proxy.

    - **Ningún perfil la establece**: la cabecera depende del proxy que haya delante de cada instancia.
    - **El indicador no la usa**: sigue leyendo `X-Forwarded-For`, como explica
      [La vista del servidor](../connection_checks.md#server-view).
