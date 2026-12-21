# 🧰 Comprobación de la seguridad de la conexión: detrás de un proxy inverso

LibreFolio **detrás de un proxy inverso** como Nginx, Caddy, Traefik o Tailscale Serve: qué cabeceras debe enviar el
proxy, qué estableces en el `.env` de LibreFolio y, proxy por proxy, dónde se escribe cada cosa.

Para ver lo que obtienen tus usuarios (indicador, vista del servidor, cookie de sesión), empieza por
[Comprobar la seguridad de la conexión](../connection_checks.md).

| Página | Qué cubre |
| --- | --- |
| 🧭 [La dirección del visitante detrás de un proxy](visitor_address.md) | Cómo llega la dirección del visitante a LibreFolio, por qué cuenta y las dos formas de darla |
| 🗺️ [El camino, instalación por instalación](paths.md) | Qué dirección ve LibreFolio en las cuatro instalaciones habituales, antes y después del ajuste |
| 🧩 [Tu proxy, paso a paso](per_proxy.md) | Qué escribir para Nginx, Caddy, Traefik, Tailscale y Fly.io, y cómo añadir [HSTS](per_proxy.md#hsts) |
| 🕵️ [Cuando LibreFolio no confía en tu proxy](untrusted_proxy.md) | La advertencia en el registro, qué cambia y cómo corregirlo |
| 🐳 [Tailscale Serve y Funnel con Docker](tailscale_docker.md) | Las instalaciones de Tailscale que llegan al contenedor de LibreFolio a través de Docker |

---

## 🧰 Detrás de un proxy inverso {: #reverse-proxy }

El proxy recibe la conexión HTTPS y la pasa a LibreFolio por HTTP sin cifrar.
LibreFolio se entera del HTTPS, y del visitante, solo por dos cabeceras del proxy:

| Cabecera | Qué le indica a LibreFolio |
| --- | --- |
| `X-Forwarded-Proto: https` | El navegador usa HTTPS. Con `SESSION_COOKIE_SECURE=auto` (predeterminado) la cookie de sesión se marca como `Secure`. |
| `X-Forwarded-For` | La dirección del visitante. El indicador ve desde dónde se conectan los usuarios ([La dirección del visitante](visitor_address.md#client-address)). |

Tailscale Serve y Funnel, Caddy y Traefik envían ambas por su cuenta.
Nginx no: las dos líneas que hay que añadir están en su pestaña de [Tu proxy, paso a paso](per_proxy.md#per-proxy).

**¿Navegador en HTTPS, pero cookie de sesión sin `Secure`?**
El proxy no envía `X-Forwarded-Proto`, o `SESSION_COOKIE_SECURE` está en `never`.
Los administradores ven una línea más en los detalles del indicador; el nivel sigue siendo **Conexión: segura**
(la conexión está cifrada, solo a la cookie le falta `Secure`):

> Tu navegador usa HTTPS, pero la cookie de sesión no está marcada como Secure. Haz que el proxy inverso envíe
> X-Forwarded-Proto (Nginx: `proxy_set_header X-Forwarded-Proto $scheme;`), o vuelve a poner
> SESSION_COOKIE_SECURE en auto si está en never.

1. **En la configuración del proxy**: haz que envíe `X-Forwarded-Proto` (Nginx: la primera línea de su pestaña en [Tu proxy, paso a paso](per_proxy.md#per-proxy)).
2. Recarga LibreFolio: la línea desaparece. Cierra sesión y vuelve a iniciarla: el navegador recibe una cookie `Secure`.

??? tip "⚙️ Establece `SESSION_COOKIE_SECURE` en su lugar"

    Enviar la cabecera es la mejor solución.
    Si solo accedes a LibreFolio por HTTPS, puedes escribir en su lugar **en el `.env` de LibreFolio**:

    ```bash
    SESSION_COOKIE_SECURE=always
    ```

    Reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.
    En el host, reinicia `./dev.py server` (también lee `.env`). Luego cierra sesión y vuelve a iniciarla.

    Usa `never` solo para el raro proxy que afirma usar HTTPS mientras el navegador está en HTTP sin cifrar.
    Todas las opciones: [Configuración](../configuration/sessions.md#session-cookie-secure).

---

## 🔗 Relacionado {: #related }

- 📄 **[Comprobar la seguridad de la conexión](../connection_checks.md)** — Lista de comprobación, qué muestra el indicador, la vista del servidor, …
