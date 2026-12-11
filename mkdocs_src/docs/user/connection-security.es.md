# 🔐 Seguridad de la conexión

El indicador de seguridad de la conexión en la barra lateral de LibreFolio te dice si lo que escribes —tu
contraseña, tus importes— viaja cifrado entre tu dispositivo y tu servidor. Muestra uno de
tres niveles, **segura**, **red local** o **no segura**, según la dirección que hayas abierto
y la red en la que estés. Los administradores ven además ahí cuándo las comprobaciones de seguridad de la instancia
necesitan su atención: consulta [Avisos de seguridad para administradores](#security-warnings).

Para la máxima seguridad, dale a LibreFolio una dirección HTTPS y úsala en todas partes, incluso en tu red
doméstica.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="security" data-name="connection-indicator" alt="El indicador de seguridad de la conexión en la parte inferior de la barra lateral, abierto en Conexión: red local: su motivo, que cualquiera en la misma red puede leer el tráfico, y el enlace Cómo conectarse de forma segura" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🚦 Los tres niveles

### 🟢 Conexión: segura {: #connection-secure }

Lo que escribes va cifrado, o no sale nunca del servidor.

<div class="lf-pros-cons" markdown>

| ✅ A favor | ⚠️ En contra |
|:--|:--|
| Nadie por el camino puede leerlo ni cambiarlo, ni siquiera en un Wi-Fi público. | Nada, en lo que al riesgo se refiere. |

</div>

!!! warning "📱 Tailscale sobre HTTP sin cifrar y la aplicación"

    Con Tailscale a través de una dirección `http://` sin cifrar, como `http://100.110.x.x:6040`, tu
    navegador no [instalará LibreFolio como aplicación](pwa.md). Por eso una dirección HTTPS sigue
    siendo mejor: en cuanto a riesgo, las dos son iguales, ya que Tailscale también cifra el tráfico.

👉 **Qué hacer:** nada, sigue usando esta dirección. Para la aplicación, cambia a una
[dirección HTTPS](#https-address).

??? info "🔍 Cuándo una conexión cuenta como segura"

    Los detalles indican uno de estos tres motivos:

    - **HTTPS**: cualquier dirección `https://`. Lo decide tu navegador por sí solo, independientemente de lo que vea el servidor.
    - **En el propio servidor**: `localhost`, nombres que terminan en `.localhost` y direcciones de bucle local
      como `127.0.0.1` y `::1`. Lo decide tu navegador por sí solo: el tráfico no sale de ese
      ordenador.
    - **VPN (Tailscale)**: una dirección `http://` sin cifrar dentro de los rangos de Tailscale, `100.64.0.0/10` y
      `fd7a:115c:a1e0::/48`, o un nombre que termina en `.ts.net`. Tailscale cifra el tráfico entre
      tu dispositivo y el servidor. Si, por el contrario, el servidor ve que la petición llega desde internet,
      el nivel es [red local](#connection-local-network), con el motivo «Poco claro».

### 🏠 Conexión: red local {: #connection-local-network }

Has abierto LibreFolio por `http://` sin cifrar dentro de tu red doméstica o de oficina, por ejemplo en
`http://192.168.1.100:6040`, la dirección que usan otros dispositivos tras una
[instalación](installation.md) estándar.

<div class="lf-pros-cons" markdown>

| 🤷 Te conformas con | ⚠️ En contra |
|:--|:--|
| Una conexión que no necesita configuración y cuyo tráfico se queda dentro de tu red. | Nada está cifrado: cualquiera en la misma red, como un invitado en tu Wi-Fi, podría leer el tráfico, contraseña incluida. |

</div>

👉 **Qué hacer:** usa la [dirección HTTPS](#https-address) también en casa.

El mismo nivel aparece con un motivo que empieza por *Poco claro* cuando LibreFolio no puede saber dónde estás
realmente: el consejo no cambia.

??? info "🔍 Cuándo una conexión cuenta como red local"

    **Una dirección local por `http://` sin cifrar**: una dirección en `10.x`, `172.16.x` a `172.31.x`,
    `192.168.x` o `169.254.x`, una dirección IPv6 de enlace local o local única (ULA), o un nombre que termina en
    `.local`, `.lan`, `.home.arpa` o `.internal`, o sin ningún punto, como
    `http://nas:6040`. Un nombre corto de Tailscale MagicDNS, como `http://my-server:6040`, tampoco tiene punto,
    así que cuenta aquí: la IP de Tailscale o el nombre completo que termina en `.ts.net` cuenta como
    [segura](#connection-secure).

    **Poco claro**: tu navegador juzga la dirección que has abierto, y después el servidor informa de dónde
    ve llegar la petición, solo el tipo de dirección y nunca tu dirección IP. El servidor
    puede confirmar el veredicto del navegador o volverlo incierto, pero nunca hacer que una conexión cuente como
    segura; hasta que responde, se mantiene el veredicto del navegador. Cuando ambos no coinciden, el nivel es
    red local y el motivo empieza por *Poco claro*:

    - una dirección de aspecto público que el servidor ve llegar desde tu red local, desde Tailscale
      o desde el propio servidor, por ejemplo mediante DNS dividido (split DNS) o un proxy local;
    - una dirección local o de Tailscale que el servidor ve llegar desde internet.

    El tráfico no está cifrado y LibreFolio no puede saber dónde estás realmente.

### 🔴 Conexión: no segura {: #connection-not-secure }

Has llegado a LibreFolio por `http://` sin cifrar desde internet, por ejemplo a través de un puerto abierto en
tu router. En un teléfono, un punto rojo en el botón de menú te avisa incluso con la barra lateral cerrada.

<div class="lf-pros-cons" markdown>

| ✅ A favor | ⚠️ En contra |
|:--|:--|
| Ninguno. | Las contraseñas y los datos viajan en texto claro por redes que no controlas: cualquiera por el camino podría leerlos o incluso cambiarlos. |

</div>

👉 **Qué hacer:** evita esta dirección. Si eres quien ejecuta el servidor, dale a LibreFolio una
[dirección HTTPS](#https-address) y deja de exponer HTTP sin cifrar. Después cambia tu contraseña:
**Configuración** → [**Perfil**](settings/profile/index.md) → **Cambiar contraseña**. Esto además cierra la sesión en todos los demás dispositivos
que hayan iniciado sesión en tu cuenta.

??? info "🔍 Cuándo una conexión cuenta como no segura"

    **Una dirección pública por `http://` sin cifrar**: una dirección o nombre que no es local, no es Tailscale
    ni es el propio servidor, como una IP pública o un nombre de dominio como
    `http://myhome.duckdns.org:6040`. El nivel se mantiene cuando el servidor también ve la petición llegar
    desde internet, o no puede saberlo. Si ve la petición llegar desde tu red local, desde
    Tailscale o desde el propio servidor, el nivel es [red local](#connection-local-network),
    con el motivo «Poco claro».

---

## 🔒 Cómo conectarse de forma segura {: #https-address }

Dale a LibreFolio una dirección HTTPS y usa solo esa. Quien ejecute el servidor la configura de
una de dos maneras:

- **Tailscale**, sin abrir ningún puerto en tu router: Tailscale Serve da una dirección HTTPS a los
  dispositivos de tu tailnet, y Funnel da una pública que no necesita Tailscale en tus dispositivos. Consulta
  [Exponer de forma segura](../admin/service_exposure.md).
- **Un proxy inverso** con un certificado TLS, como Caddy, Traefik o Nginx: consulta
  [Docker avanzado](../admin/docker_advanced/index.md).

Después sigue unos cuantos buenos hábitos:

- usa la dirección `https://` en todos los dispositivos, también en casa;
- guárdala en marcadores y actualiza los marcadores antiguos y los accesos directos de la pantalla de inicio que todavía apunten a
  `http://`;
- si no ejecutas el servidor, pide la dirección a quien lo haga;
- comprueba el indicador: debería mostrar **Conexión: segura**.

Si ejecutas el servidor, [Comprobar la seguridad de la conexión](../admin/connection_checks.md) muestra cómo
verificar el resultado.

---

## 🛡️ Avisos de seguridad para administradores {: #security-warnings }

Si eres administrador, esa misma línea también te indica, en todas las páginas, cuándo las comprobaciones de seguridad
de tu instancia necesitan tu atención: los errores y avisos que **Configuración** →
**Administración** → **Seguridad** enumera y cuenta en su pestaña.

- **Un punto en el icono.** Un pequeño punto aparece en la esquina del escudo de esa línea, con la barra lateral
  desplegada o contraída: rojo cuando al menos una comprobación es un error, ámbar cuando solo hay
  avisos.
- **Un enlace en los detalles.** Haz clic en la línea: después del motivo, un enlace indica el recuento, como
  **2 avisos de seguridad**, errores incluidos. Abre la pestaña **Seguridad**, donde cada hallazgo indica
  qué va mal, y cierra los detalles.
- **El recuento en palabras.** Con la barra lateral contraída, señalar el escudo muestra el nivel y el
  recuento, como *Conexión: segura — 2 avisos de seguridad*. Un lector de pantalla lee lo mismo, con la
  barra lateral desplegada o contraída.
- **En un teléfono**, la barra lateral se oculta tras el botón de menú, así que el botón también lleva el punto: rojo
  con un error, o cuando la conexión es [no segura](#connection-not-secure), ámbar solo con avisos.
  Abre el menú para ver la línea.
- **La cookie de sesión.** En una dirección `https://` cuya cookie de sesión no está marcada como `Secure`,
  los detalles muestran un aviso más, que no cuentan ni el punto ni el enlace: LibreFolio no sabe
  que hay HTTPS. Consulta [Comprobar la seguridad de la conexión](../admin/connection_checks.md).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="security" data-name="connection-indicator-attention" alt="La línea de conexión de un administrador con hallazgos de seguridad: un punto rojo en el escudo y, en los detalles abiertos, el enlace que da el recuento de errores y avisos" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

El punto sigue a la pestaña **Seguridad**: la información nunca se cuenta, así que con solo información, o
con nada, no hay punto. LibreFolio lee las comprobaciones una sola vez, cuando se abre en tu navegador:
después de corregir algo en el servidor y reiniciarlo, recarga la página o haz clic en **Volver a comprobar** en
la pestaña. Los demás usuarios nunca ven el punto ni el enlace, y su navegador nunca pide las comprobaciones.
Qué significa cada comprobación y cómo corregirla: «Seguridad» en
[Configuración global](../admin/settings/security_tab.md#security-tab).

---

## 🧭 Lo que el indicador no hace

El indicador describe la conexión que estás usando ahora mismo y da consejos. Hay tres cosas que
quedan fuera de su alcance.

**No bloquea nada.** Es un consejo, no una medida de control. Y como describe la conexión del
dispositivo en el que estás, el mismo LibreFolio puede mostrar **Conexión: segura** en tu portátil y
**Conexión: no segura** en tu teléfono.

**No comprueba los certificados.** Un certificado autofirmado que hayas aceptado en el navegador
muestra **Conexión: segura**. El tráfico está cifrado, pero nadie garantiza que el servidor sea
realmente el tuyo.

**No siempre puede ver dónde estás.** Cuando LibreFolio se ejecuta en Docker Desktop y está expuesto
directamente, o está detrás de un proxy que no pasa tu dirección en `X-Forwarded-For`, el servidor
ve a todos los visitantes como locales. El HTTP sin cifrar desde internet muestra entonces
**Conexión: red local**, con el motivo «Poco claro», en lugar de **Conexión: no segura**. Docker Engine en
Linux conserva tu dirección.

Sea lo que sea lo que muestre el indicador, el consejo sigue siendo el mismo: usa la dirección HTTPS.

---

## 🔗 Relacionado

- 🌐 **[Exponer de forma segura](../admin/service_exposure.md)** — Tailscale, de una VPN privada a una
  dirección HTTPS pública
- 🔍 **[Comprobar la seguridad de la conexión](../admin/connection_checks.md)** — Para administradores: la
  dirección HTTPS, la cookie de sesión y el proxy inverso
- 🐳 **[Docker avanzado](../admin/docker_advanced/index.md)** — Archivo Compose, variables de entorno,
  proxy inverso
- 📝 **[Configuración](../admin/configuration/index.md)** — Todas las opciones del archivo `.env`
- 📦 **[Instalación con Docker](installation.md)** — Acceso local y remoto después de instalar
- 📱 **[Instalar como aplicación (PWA)](pwa.md)** — Necesita una dirección HTTPS
