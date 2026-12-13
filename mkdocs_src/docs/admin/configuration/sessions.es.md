# 🔑 Sesiones de inicio de sesión y proxies inversos {: #sessions-and-proxies }

## `JWT_SECRET` {: #jwt-secret }

Clave que firma las sesiones de inicio de sesión. Consulta [Mantener a los usuarios con la sesión iniciada](../index.md#session-persistence).

**Valor predeterminado**: _sin establecer_.

**`JWT_SECRET`** sin establecer, vacía o solo con espacios: se genera una clave nueva en cada arranque, así que todos vuelven a iniciar sesión tras un reinicio. `JWT_SECRET_FILE` la lee desde un archivo en su lugar: consulta [Secretos](../configuration_secrets/secrets.md#secrets).

## `SESSION_COOKIE_SECURE` {: #session-cookie-secure }

Cuándo se envía la cookie de la sesión de inicio de sesión solo por HTTPS: `auto` (si el navegador usa HTTPS), `always` o `never`. Consulta [HTTPS y proxies inversos](#https-and-proxies).

**Valor predeterminado**: `auto`.

### 🔒 HTTPS y proxies inversos — la cookie de sesión {: #https-and-proxies }

`SESSION_COOKIE_SECURE` decide cuándo la cookie que mantiene a los usuarios con la sesión iniciada es `Secure`: el navegador la envía entonces solo por HTTPS. No importan las mayúsculas ni los espacios alrededor del valor; cualquier otro valor detiene el servidor al arrancar con un error.

| Valor | Cuándo usarlo |
| --- | --- |
| `auto` (predeterminado) | `Secure` cuando el navegador llegó a LibreFolio por HTTPS, es decir, cuando el proxy inverso lo indica con el encabezado `X-Forwarded-Proto: https` (solo cuenta el primer valor). No hay ninguna lista de proxies de confianza que configurar: el encabezado solo puede activar `Secure`, nunca desactivarlo. Por HTTP sin cifrar (`http://localhost:6040`, una IP de LAN, la IP de Tailscale de los niveles 1 y 2 en [Exponer de forma segura](../service_exposure.md)) la cookie no es `Secure` y el inicio de sesión funciona. |
| `always` | Siempre `Secure`: una instalación a la que se accede solo por HTTPS. Por HTTP sin cifrar, el navegador descarta la cookie y el inicio de sesión no persiste: la siguiente página te devuelve a la página de inicio de sesión. |
| `never` | Nunca `Secure`. Es la salida cuando un proxy envía `X-Forwarded-Proto: https` a un navegador que usa HTTP sin cifrar, como Nginx con un `proxy_set_header X-Forwarded-Proto https;` codificado de forma fija en un bloque `server` de HTTP sin cifrar: con `auto`, ese navegador sería devuelto a la página de inicio de sesión después de cada inicio de sesión. Es mejor corregir el proxy (`$scheme` en lugar de `https`); `never` es el recurso de emergencia. |

Con `auto`, detrás de un proxy inverso HTTPS el proxy debe enviar `X-Forwarded-Proto`:

- **Tailscale Serve y Funnel** (niveles 3 y 4 en [Exponer de forma segura](../service_exposure.md)), **Caddy** y **Traefik** lo envían por su cuenta: no hay nada que configurar.
- **Nginx** no lo hace. **En la configuración de Nginx**, en el bloque `location` que hace de proxy de LibreFolio, añade:

    ```nginx
    proxy_set_header X-Forwarded-Proto $scheme;
    ```

- **Cualquier otro proxy**: haz que envíe el encabezado. O, si solo se puede acceder a LibreFolio a través de él, **en `.env`**:

    ```bash
    SESSION_COOKIE_SECURE=always
    ```

Para comprobar en tu navegador si la cookie de sesión es `Secure`: [Comprobar la seguridad de la conexión](../connection_checks.md#session-cookie).

## `LIBREFOLIO_CLIENT_IP_HEADER` {: #librefolio-client-ip-header }

Detrás de un proxy inverso, el encabezado en el que transmite la dirección del visitante, como `Fly-Client-IP` en Fly.io. Consulta [La dirección del visitante](../connection_proxy/visitor_address.md#client-address).

**Valor predeterminado**: _sin establecer_.

Establécela solo si todas las solicitudes atraviesan ese proxy.
