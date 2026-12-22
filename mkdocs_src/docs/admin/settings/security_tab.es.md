# 🛡️ Seguridad {: #security-tab }

**Dónde:** **Configuración › Administración › Seguridad**. Solo los administradores tienen la pestaña. Comprueba cómo está configurada la instancia y enumera primero lo que requiere tu atención.
No es la categoría 🛡️ **Seguridad** de Configuración global, que contiene **Registro** y **Requerir verificación por correo electrónico**.

<div class="screenshot-container" style="max-width: 800px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="security" alt="La pestaña Seguridad: los hallazgos, luego las comprobaciones superadas"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🚦 Qué enumera {: #security-findings }

Cada hallazgo indica qué va mal, con un icono y un color: ❌ un **error**, ⚠️ una **advertencia** o ℹ️ una **información**. Primero los errores, luego las advertencias y después la información; a igual gravedad, el orden de esta tabla.

| Comprobación | Cuándo genera un hallazgo | Su enlace |
|---|---|---|
| Clave de firma de sesión | ℹ️ La clave es aleatoria: cada reinicio cierra la sesión a todos; define `JWT_SECRET` para mantener la sesión iniciada. ⚠️ La clave tiene menos de 32 caracteres. ❌ No se puede leer su `JWT_SECRET_FILE` | — |
| Secretos definidos dos veces | ⚠️ Un secreto está definido tanto directamente como mediante su variable `_FILE`: prevalece el valor directo | — |
| Clave de la instancia | ❌ No se puede usar. ⚠️ Su carpeta o su archivo está abierto a otros usuarios | — |
| Cookie de sesión | ⚠️ `SESSION_COOKIE_SECURE=never`: la cookie también viaja por HTTP sin cifrar | — |
| Dirección del visitante | ⚠️ Desde el inicio, las solicitudes llegaron a través de un proxy inverso en el que LibreFolio no confía: los límites por dirección del visitante no se aplican a esas solicitudes. ℹ️ Desde el inicio, se ignoraron las cabeceras de reenvío procedentes de una dirección pública. Qué hacer: [La dirección del visitante](../connection_proxy/visitor_address.md#client-address) | — |
| Protección de marcos | ℹ️ `LIBREFOLIO_FRAME_PROTECTION=false`: cualquier sitio puede mostrar LibreFolio en un marco. ⚠️ Lo mismo mientras `LIBREFOLIO_FRAME_ANCESTORS` indica páginas: la lista no tiene efecto | — |
| Nivel de log | ℹ️ `DEBUG` o `TRACE` | — |
| Modo de prueba | ❌ `LIBREFOLIO_TEST_MODE` está activado fuera de las ejecuciones de prueba de LibreFolio: se sirven proveedores de datos que existen solo para las pruebas y los datos se guardan en la carpeta de datos de prueba | — |
| Límite de carga de una restauración | ❌ `LIBREFOLIO_BACKUP_MAX_UPLOAD_MB` no se puede usar (un número entero de megabytes, `0` para sin límite): las cargas de restauración se rechazan hasta que se corrija. Se considera superada con un límite, como *Una restauración acepta archivos de hasta 500 MB.*, o sin ninguno | — |
| Tamaño descomprimido de una restauración | ❌ `LIBREFOLIO_BACKUP_MAX_RESTORE_MB` no se puede usar (un número entero de megabytes, `0` para sin límite): las comprobaciones de restauración se rechazan hasta que se corrija. Se considera superada con un límite, como *Una comprobación de restauración acepta archivos que se descomprimen hasta 4000 MB.*, o sin ninguno | — |
| Inicios de sesión fallidos | ⚠️ El límite está desactivado: `LIBREFOLIO_LOGIN_LIMIT=off` | — |
| Servidor de correo electrónico | ❌ Un valor de `LIBREFOLIO_SMTP_*` no se puede usar: el correo electrónico permanece desactivado hasta que se corrija | **Abrir la pestaña Correo electrónico** |
| Cifrado del correo electrónico | ⚠️ Los correos electrónicos, sus enlaces y la contraseña SMTP viajan sin cifrar a un servidor fuera de tu red local | **Abrir la pestaña Correo electrónico** |
| Enlaces en los correos electrónicos | ℹ️ El correo electrónico funciona, pero `LIBREFOLIO_PUBLIC_URL` no está definida. ⚠️ `LIBREFOLIO_PUBLIC_URL` no se puede usar al inicio de un enlace | **Abrir la pestaña Correo electrónico** |
| Secretos de los plugins | ❌ Los secretos de plugins de toda la instancia no se pueden leer con la clave de la instancia | **Abrir la configuración de plugins**, en **Configuración › Plugins** |
| Comprobación de la clave | ❌ La clave de la instancia no es aquella con la que se escribieron los datos de esta instancia: vuelve a poner la clave correcta, o acepta la nueva a propósito ([La comprobación de la clave](../configuration_secrets/instance_key.md#instance-key-check)) | **Abrir la configuración de plugins**, en **Configuración › Plugins** |
| Registro abierto, comprobado por tu navegador | ⚠️ **Registro** está en **Abierto** y llegaste a LibreFolio en una dirección fuera de tu red local, como en [la advertencia sobre las páginas](registration.md#open-registration-warning) | **Cambiar quién puede registrarse**, en **Configuración global**. Ninguno cuando `LIBREFOLIO_REGISTRATION` establece el modo: en su lugar, el hallazgo nombra esa variable |
| Un script bloqueado, comprobado por tu navegador | ⚠️ Un script que LibreFolio no envió, añadido por un proxy, una CDN o una extensión del navegador, fue bloqueado en esta pestaña del navegador: el hallazgo nombra sus fuentes. Desaparece cuando cierras la pestaña. No se corrige en el servidor, sino en el proxy, la CDN o la extensión: [Un script que no enviaste](../configuration_security/csp.md#csp-blocked-script) | — |

Cada fila tiene un botón de ayuda, elegido según quién puede resolver la comprobación:

- 📖 **Guía**: puedes resolverla por tu cuenta, en el servidor. El botón, que también se muestra en las comprobaciones superadas, abre la página de esta guía que explica esa comprobación, en una pestaña nueva y en tu idioma cuando está traducida.

Una comprobación sin página propia y sin soporte no tiene botón.

Los hallazgos sin enlace se corrigen en la configuración del servidor (**archivo `.env`**) y requieren un reinicio: qué hacer para cada uno está en la tabla de [Comprobaciones al arrancar](../configuration_security/startup_checks.md#startup-checks), donde el log del servidor informa de las mismas comprobaciones.

---

## 🔢 El número en la pestaña {: #security-badge }

**Seguridad** muestra cuántos errores y advertencias enumera; **Administración** muestra el mismo número, visible desde cada pestaña de Configuración. La información se enumera, pero nunca se cuenta: si solo hay información, no hay número, y la pestaña tampoco dice *Nada requiere tu atención.*

Fuera de Configuración, el mismo recuento te acompaña en cada página, como un punto en la línea de conexión situada al final de la barra lateral: rojo con al menos un error, ámbar solo con advertencias, ninguno solo con información.

Haz clic en la línea: después de su motivo, los detalles enlazan a esta pestaña con el recuento, por ejemplo **2 advertencias de seguridad**, errores incluidos. En un teléfono, el botón de menú también lleva el punto. Cómo se ve: [Advertencias de seguridad para administradores](../../user/connection-security.md#security-warnings).

---

## 🔄 Cuándo comprueba {: #security-refresh }

LibreFolio lee las comprobaciones una vez, en cuanto se abre en tu navegador, sea cual sea la página: la línea de conexión de la barra lateral las solicita, así que el punto y el número de la pestaña ya están ahí cuando abres **Configuración**. Si esa lectura falla, abrir **Configuración** lo vuelve a intentar.

Las comprobaciones no cambian mientras usas la aplicación: después de cambiar la configuración del servidor (archivo `.env`) y reiniciar, haz clic en **Comprobar de nuevo**, en la parte superior de la pestaña, o recarga la página.

El hallazgo de registro abierto sigue a **Registro** de inmediato: guardarlo en Configuración global actualiza la lista, el número y el punto.

- ⏳ Hasta la primera respuesta, la pestaña muestra filas de marcador de posición.
- ⚠️ Cuando no se pueden leer las comprobaciones, la pestaña dice *No se pudieron cargar las comprobaciones de seguridad.*, con **Reintentar**. Después de una **Comprobar de nuevo** que falla, los últimos resultados permanecen listados más abajo.

---

## ✅ Comprobaciones superadas {: #security-passed }

Sin ningún hallazgo, la pestaña dice *Nada requiere tu atención.*

Debajo de los hallazgos, una sección plegada, **N comprobaciones superadas**, enumera las comprobaciones superadas, cada una con su propia frase (por ejemplo, *Las sesiones se firman con una clave establecida por el administrador.*): haz clic en ella para desplegarla. El correo electrónico desactivado, o enviado sin cifrar a un servidor de tu propia red, cuenta como superado y así lo indica allí.
