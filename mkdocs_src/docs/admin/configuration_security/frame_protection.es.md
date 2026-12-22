# 🖼️ Protección de marcos {: #frame-protection }

Otro sitio podría mostrar LibreFolio dentro de un marco oculto y hacer que hagas clic en él sin saberlo. Por eso solo
las páginas propias de LibreFolio pueden mostrarlo en un marco. El navegador rechaza cualquier otra página, salvo que
incluyas su dirección en la lista.

| Opción | Qué hace | Valor predeterminado |
| --- | --- | --- |
| `LIBREFOLIO_FRAME_PROTECTION` | Solo las páginas permitidas pueden mostrar LibreFolio en un marco. | `true` |
| `LIBREFOLIO_FRAME_ANCESTORS` | Las direcciones de las demás páginas permitidas. | ninguna |

## 🏠 Mostrar LibreFolio en Home Assistant {: #frame-home-assistant }

1. **En el archivo `.env` de LibreFolio**, añade la dirección de **Home Assistant**, no la de LibreFolio:

    ```env
    LIBREFOLIO_FRAME_ANCESTORS=https://ha.example.org:8123
    ```

2. Reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.

3. **En Home Assistant**, abre **Settings › Dashboards › Add dashboard**, elige el panel de tipo página web y dale la
   dirección **de LibreFolio**, como `https://ha.example.org:6040`. Home Assistant lo explica en
   [Dashboards](https://www.home-assistant.io/dashboards/dashboards/).

Si abres Home Assistant en una dirección pública y la dirección de LibreFolio lleva a tu red doméstica, Chrome puede
bloquear el marco: si pide permiso para acceder a los dispositivos de tu red local, concédelo.

!!! warning "Iniciar sesión solo funciona cuando ambas direcciones son del mismo sitio"

    - **Mismo esquema**: ambas `https` o ambas `http`. Un Home Assistant en `https` no puede mostrar de ninguna manera
      un LibreFolio en `http`.
    - **Mismo nombre, o mismo dominio**: un nombre con dos puertos (`ha.example.org:8123` y `ha.example.org:6040`), o
      dos nombres de un mismo dominio tuyo (`ha.example.org` y `folio.example.org`).

    De lo contrario, el marco muestra la página de inicio de sesión y el inicio de sesión no funciona: el navegador no
    permite que la sesión de un sitio entre en el marco de otro. Dos nombres bajo un dominio compartido, como
    `duckdns.org`, son dos sitios distintos.

## ✍️ Escribir la lista {: #frame-ancestors }

Una o varias direcciones, separadas por comas, cada una como `http://name`, `https://name`, con `:port` cuando no es el
habitual:

```env
LIBREFOLIO_FRAME_ANCESTORS=https://ha.example.org:8123,http://dashboard.lan:3000
```

Después del nombre y el puerto no va nada, ni siquiera una `/`, y no hay comodines `*`. Un nombre contiene letras,
dígitos, `-` y `.`; escribe una dirección IP como `192.168.1.10`, nunca como una IPv6. Un valor que no es válido detiene
el servidor al arrancar e indica de qué dirección se trata.

Con una lista, LibreFolio envía `Content-Security-Policy: frame-ancestors 'self' …` con tus direcciones, y ningún
`X-Frame-Options`, una cabecera más antigua que no puede nombrarlas. Sin lista envía ambas cabeceras.

## 🔓 Desactivar la protección {: #frame-protection-off }

`LIBREFOLIO_FRAME_PROTECTION=false` permite que **cualquier** página muestre LibreFolio en un marco, y entonces la lista
no tiene efecto. Es preferible la lista: abre la puerta solo a tus propias páginas.

## 🩺 Qué dicen las comprobaciones {: #frame-protection-check }

Es la comprobación `platform.frame_protection` de las [comprobaciones al arrancar](startup_checks.md#startup-checks), que
aparece también en **Configuración › Administración › Seguridad**:

| Protección | Lista | La comprobación |
| --- | --- | --- |
| Activada | con o sin lista | Superada, entre las [comprobaciones superadas](../settings/security_tab.md#security-passed). |
| Desactivada | ninguna | Una información: cualquier sitio puede mostrar LibreFolio en un marco. |
| Desactivada | con direcciones | Una advertencia: la lista no tiene efecto. |

Las reglas que [LibreFolio aplica en sus páginas](csp.md#csp) (`object-src`, `base-uri`, `form-action`) no dependen de
estas opciones.
