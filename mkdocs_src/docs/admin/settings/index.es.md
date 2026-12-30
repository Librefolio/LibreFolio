# ⚙️ Configuración global

La configuración global se aplica a toda la instancia y a cada usuario. Se guarda en la base de datos.

Solo los administradores tienen la pestaña para verla y cambiarla. No es secreta: la aplicación la lee para cada usuario con sesión iniciada (el límite de carga, los valores predeterminados de las [Preferencias](../../user/settings/preferences.md)…) y cualquier usuario con sesión iniciada puede leerla a través de la API.

Algunos tienen una variable en el archivo `.env` que los fija o que prevalece: cada configuración lo indica en [Qué hace cada configuración](what_each_setting.md).

---

## ✏️ Cambiar una configuración {: #change }

Desbloquea la pestaña, edita, guarda.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="global-settings" alt="Configuración global, pestaña bloqueada: las categorías a la izquierda, cada configuración con su valor, luego el estado del planificador, su planificación y las cachés del servidor"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

➡️ [Cambiar una configuración](change.md)

## 📋 Qué hace cada configuración {: #what-each-setting }

Cada configuración, su valor predeterminado y cuándo cambiarla.

➡️ [Qué hace cada configuración](what_each_setting.md)

## 🚪 Quién puede registrarse {: #who-can-sign-up }

**Abierto**, **Por invitación** o **Cerrado**, y la advertencia de una instancia abierta.

➡️ [Quién puede registrarse](registration.md)

## 🕐 Planificador de datos de mercado {: #scheduler }

Las actualizaciones automáticas de precios, tipos y perfiles, su planificación y su registro.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="scheduler-config" alt="El cuadro Configuración de la planificación: el reloj UTC del servidor, la zona horaria, el intervalo de actualización, las horas y los días de sincronización y el horizonte de lookback"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

➡️ [Planificador de datos de mercado](scheduler.md)

## ⏸️ Pausas de los proveedores {: #about-provider-pauses }

Qué ocurre cuando un proveedor responde «demasiadas solicitudes».

➡️ [Pausas de los proveedores](provider_pauses.md)

## 🗄️ Cachés del servidor {: #about-server-caches }

Las respuestas de los proveedores y los resultados guardados en memoria, y cómo vaciarlos.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="cache-panel" alt="El panel Estado de la caché: cada caché con su tamaño frente al máximo, su duración y un botón Vaciar, bajo Actualizar y Vaciar todo"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

➡️ [Cachés del servidor](server_caches.md)

## 🛡️ Seguridad {: #security }

Las comprobaciones de la configuración de la instancia.

<div class="screenshot-container" style="max-width: 800px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="security" alt="La pestaña Seguridad: los hallazgos, luego las comprobaciones superadas"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

➡️ [Seguridad](security_tab.md)

---

## 🗂️ Configuración › Administración {: #administration }

**Dónde:** **Configuración** (icono de engranaje en la barra lateral) › **Administración**, en el extremo derecho de la barra de pestañas en una pantalla ancha. Solo los administradores tienen el grupo.
Haz clic en **Administración**: se abren **Configuración global** y una segunda fila de pestañas debajo de la primera.

| Pestaña | Para qué sirve |
|---|---|
| ⚙️ **Configuración global** | La configuración de esta página |
| 👥 **Usuarios** | Las cuentas, las invitaciones y los enlaces de restablecimiento de contraseña: [Usuarios e invitaciones](../users/index.md) |
| 💾 **Copia de seguridad** | Toda la instancia en un único archivo y su restauración: [Copia de seguridad, restauración y traslado](../backup_restore/index.md); para crear una desde la aplicación, empieza por el [inicio rápido](../backup_restore/index.md#quick-start) |
| ✉️ **Correo electrónico** | Si LibreFolio puede enviar correos electrónicos y un correo de prueba: [Correo electrónico](../email/index.md) |
| 🛡️ **Seguridad** | Cómo está configurada la instancia y qué requiere tu atención: [Seguridad](security_tab.md#security-tab) |

- 👤 Un usuario que no es administrador no tiene ni el grupo ni sus pestañas: su **Configuración** termina con **Acerca de**, y un enlace a una pestaña del grupo abre su **Perfil**.
- 🔁 Haz clic en **Administración** mientras una de sus pestañas está abierta: esa pestaña permanece abierta.
- 🔗 Cada pestaña tiene su propia dirección, para un marcador o un enlace: `/settings/admin/global`, `/settings/admin/users`, `/settings/admin/backup`, `/settings/admin/email`, `/settings/admin/security`; `/settings/admin` abre la primera pestaña del grupo. La dirección sigue a la pestaña abierta, y **Atrás** vuelve a la anterior.
- 🔢 Un número en **Seguridad**, repetido en **Administración**, cuenta los errores y advertencias de las [comprobaciones de seguridad](security_tab.md#security-tab).
- 📱 En un teléfono, las pestañas muestran solo sus iconos; el título de la página nombra la pestaña abierta.

### 🟠 Puntos y números: qué mirar {: #attention }

Sin mensajes, LibreFolio señala algunas cosas que un administrador debería mirar: un punto o un número en **Configuración** en la barra lateral, después en la pestaña y en la sección que hay que abrir.

| Qué ha pasado | Dónde mirar |
|---|---|
| Una tarea de datos de mercado ha fallado tres veces seguidas o más | **Configuración Global** › **Tarea de actualización** |
| El espacio usado supera el 90 % de su límite | **Configuración Global** › **Memoria** |
| Una restauración se ha deshecho | **Copia de seguridad** |
| Ninguna copia de seguridad sana en más de 30 días, o ninguna conservada después de que una restauración haya hecho sitio | **Copia de seguridad** |

- 👁️ Al abrir ese lugar, sus puntos se apagan, para ti, en todos los dispositivos. Los demás administradores conservan los suyos.
- 🔁 Vuelven por algo nuevo: otra restauración deshecha, fallos que empiezan de nuevo después de una ejecución correcta, el espacio otra vez por encima del umbral después de haber bajado, u otros 30 días sin una copia.
- 🛡️ El número de las comprobaciones de seguridad es distinto: permanece hasta que se resuelvan.

---

## 🔗 Relacionado {: #related }

- 📝 **[Variables de entorno](../configuration/index.md)** — La configuración que, en su lugar, está en el archivo `.env`
- 👥 **[Usuarios e invitaciones](../users/index.md)** — Las cuentas de la instancia, las invitaciones y los enlaces de restablecimiento de contraseña
- 👤 **[Preferencias del usuario](../../user/settings/preferences.md)** — Lo que cada usuario puede cambiar por sí mismo
- 🧑‍💻 Para desarrolladores: **[Sistema de configuración](../../developer/architecture/settings/index.md)**,
  **[Catálogo de cachés](../../developer/architecture/settings_cache.md)**,
  **[Planificador de datos de mercado](../../developer/backend/scheduler/index.md)** y
  **[Comprobaciones de configuración](../../developer/architecture/security/configuration-checks.md#configuration-checks)**
