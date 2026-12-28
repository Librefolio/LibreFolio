# 🛡️ La Content-Security-Policy {: #csp }

Indica al navegador qué puede ejecutar una página y a dónde puede conectarse. LibreFolio **siempre aplica** una, en
cada perfil, sin ninguna opción para desactivarla.

En el caso habitual no te pide nada: solo importa cuando algo entre
LibreFolio y el navegador añade un script a la página ([Un script que no enviaste](#csp-blocked-script)).

| Qué | Política | Efecto |
|---|---|---|
| Cada página de LibreFolio: la aplicación web, la documentación (`/mkdocs`) y, donde están activas, las páginas propias de la API en `/api/v1/docs` y `/api/v1/redoc` | `object-src 'none'; base-uri 'self'; form-action 'self'` | Ningún contenido de plugin (`<object>`, `<embed>`), ningún `<base>` y ningún formulario hacia otro sitio: LibreFolio no usa ninguno. Un PDF no es una página: no lleva nada de esto. |
| Las páginas de la aplicación web | `script-src`: solo los scripts propios de LibreFolio; sus scripts en línea se permiten por su hash, calculado a partir de los archivos de la aplicación web | Un script escrito en la página por cualquier otra persona no se ejecuta. |
| Las páginas de la aplicación web | `worker-src 'self' blob:` | Los workers del lector de PDF. |
| Las páginas propias de la API en `/api/v1/docs` y `/api/v1/redoc`, solo donde `LIBREFOLIO_API_DOCS` está activo | `script-src 'self' https://cdn.jsdelivr.net`, `worker-src 'self' blob:`, `connect-src 'self'` | Páginas propias de LibreFolio, no de FastAPI: Swagger UI y ReDoc desde `cdn.jsdelivr.net` en una versión fija, con un checksum que el navegador verifica (Subresource Integrity). Sus scripts de inicio vienen de tu instancia: ningún script en línea, ningún Google Fonts. El worker es la búsqueda de ReDoc. Con las páginas desactivadas, nada de esto existe. |
| Los scripts de la compilación de la aplicación web, los archivos bajo `/_app/` | `script-src 'self'`, el mismo `connect-src` que las páginas, `worker-src 'self' blob:`, `object-src 'none'`, `base-uri 'self'` | Se aplica solo si un navegador ejecuta uno de estos archivos como **worker**: carga los scripts propios de LibreFolio y nada más, y se conecta solo a donde pueden las páginas. Hoy el único worker iniciado desde un archivo es el que procesa precios; el worker del lector de PDF se inicia desde un `blob:` y conserva la política de la página. |
| Las páginas de la aplicación web | `connect-src 'self'`, y el origen de [`LIBREFOLIO_PUBLIC_URL`](../configuration_accounts/sign_ups.md#accounts) cuando está configurado | A dónde puede enviar peticiones la página: solo a tu propia instancia. |
| Cada respuesta, con [Protección de marcos](frame_protection.md#frame-protection) activada (el valor predeterminado) | `frame-ancestors 'self'`, y después las direcciones de `LIBREFOLIO_FRAME_ANCESTORS` | Solo las páginas propias de LibreFolio, y las páginas que incluyas en la lista, pueden mostrarlo en un marco. |

**No** aplica `default-src`, `style-src`, `img-src`, `font-src` ni `frame-src`: las imágenes, los estilos, las fuentes
y los marcos quedan libres. Los iconos y avatares alojados en otros sitios llegan al navegador a través de tu instancia;
[Lo que contacta el navegador de quien mira](../privacy_for_hosts.md#browser-requests) enumera las excepciones. Si otra
página puede mostrar LibreFolio en un marco lo decide solo la
[Protección de marcos](frame_protection.md#frame-protection).

Cuando recompilas la aplicación web desde las fuentes mientras LibreFolio se ejecuta, los hashes siguen la nueva
compilación: no necesitas reiniciarlo.

??? note "📄 La vista previa de PDF no pide nada a terceros"

    El motor del lector es una copia propia de LibreFolio, y `connect-src` se mantiene limitado a la dirección propia
    de LibreFolio. Si no se puede acceder a esa copia, la vista previa muestra el lector de PDF propio de tu
    navegador.

    Lo único que el lector descarga es texto en chino, japonés y coreano, y se lo pide a tu instancia
    (`/api/v1/files/pdf-fonts/…`, solo para usuarios con sesión iniciada).

    La primera vez, **el servidor** descarga la
    fuente desde `cdn.jsdelivr.net` (dirección y versión fijas), la conserva solo si su checksum (sha256) coincide con
    la lista que se distribuye con LibreFolio, y la guarda en `pdf-fonts/` de la [carpeta de caché](../filesystem.md#cache), fuera del
    directorio de datos.

    - Puedes eliminar esa carpeta: las fuentes se descargan de nuevo cuando un PDF las necesita. No forma parte de
      una copia de seguridad.
    - Una instancia que no puede acceder a `cdn.jsdelivr.net` muestra ese PDF sin esos caracteres.
    - Un archivo que no coincide con la lista se descarta, y el registro tiene una advertencia que lo nombra.

## 🕵️ Un script que no enviaste {: #csp-blocked-script }

Un proxy, una CDN o una extensión del navegador que **añada un script** a las páginas de LibreFolio se bloquea, como
cualquier otra cosa que LibreFolio no envió.

**Lo que ves:**

- la página funciona, pero puede perder la pieza que aportaba ese script: un contador, una dirección ofuscada, un
  widget de la extensión;
- la consola del navegador muestra, una vez por carga de página:

    ```text
    LibreFolio blocked a script it did not send (<source>): a proxy, a CDN or a browser extension adds it. Guide: https://<your address>/mkdocs/admin/configuration_security/#csp
    ```

    `<source>` es el origen de la dirección del script (como `https://cdn.example.com`), `inline` para un script escrito en la página, o `eval`;

- en **Configuración › Administración › Seguridad** ([Seguridad](../settings/security_tab.md#security-tab)), el navegador que lo
  encontró muestra la advertencia *Esta pestaña del navegador bloqueó un script que LibreFolio no envió (…)*, con las fuentes. La advertencia pertenece a esa pestaña
  del navegador y desaparece cuando la cierras.

Nada se envía a tu servidor: ni informe, ni petición. La consola y la pestaña son los únicos lugares donde el
navegador lo dice.

**Qué hacer:** desactiva la adición para la dirección de LibreFolio. Ninguna opción amplía la política.

| Quién añade el script | Dónde corregirlo | Qué hacer |
| --- | --- | --- |
| **Cloudflare**: Rocket Loader, Email Address Obfuscation, la configuración automática de Web Analytics | El panel de Cloudflare, para el nombre de host de LibreFolio | Desactiva Rocket Loader (*Speed › Optimization*), Email Address Obfuscation (*Scrape Shield*) y la configuración automática de Web Analytics (*Analytics & Logs › Web Analytics*). Una *Configuration Rule* lo hace solo para ese host y deja tus otros sitios como están. Los nombres de los menús cambian de vez en cuando. |
| **Nginx**: un `sub_filter` que escribe un `<script>` en las páginas | La configuración de Nginx, en el `server` o el `location` que hace de proxy de LibreFolio | Elimina ese `sub_filter`. |
| **Una extensión del navegador** que añade un script propio a cada página | El navegador | Desactívala para la dirección de LibreFolio, o prueba la página en una ventana privada, que normalmente se ejecuta sin extensiones. |

Luego recarga la página: la línea ha desaparecido de la consola. La advertencia de la pestaña Seguridad permanece
hasta que cierres esa pestaña del navegador.

## 🔗 Una dirección pública que no se puede usar {: #csp-public-url }

`LIBREFOLIO_PUBLIC_URL` añade su origen (`scheme://host`, con el puerto solo cuando no es el predeterminado) a
`connect-src`. Un valor que no se puede usar (sin `http://` o `https://`, o con un nombre de usuario o una
contraseña) no añade nada: el servidor arranca y sirve como de costumbre, y el registro tiene la advertencia
*LIBREFOLIO_PUBLIC_URL cannot be used*.

Corrige el valor en el **`.env`** ([Cuentas y registros](../configuration_accounts/sign_ups.md#accounts)).
Reinicia LibreFolio. Con Docker Compose, ejecuta `docker compose up -d`.

## 📡 La comprobación de dirección de un enlace para compartir {: #csp-address-check }

El campo **Dirección del servidor** de los diálogos de invitación y de restablecimiento de contraseña de la pestaña
[Usuarios](../users/share_link.md#server-address) no pide datos a la dirección: la política lo impediría.

Carga una imagen
diminuta y transparente desde la dirección que escribiste, `/api/v1/auth/address-probe.png`, que la política permite, y
lee su tamaño: un tamaño dice que **esta** instancia responde ahí, otro dice que responde otra cosa.
