# ⚙️ Configuración global

La configuración global se aplica a toda la instancia y a cada usuario. Se guarda en la base de datos.
Solo los administradores tienen la pestaña para verla y cambiarla. No es secreta: la aplicación la lee para cada usuario con sesión iniciada (el límite de carga, los valores predeterminados de las [Preferencias](../../user/settings/preferences.md)…) y cualquier usuario con sesión iniciada puede leerla a través de la API.

Algunos tienen una variable en el archivo `.env` que los fija o que prevalece: cada configuración lo indica en [Qué hace cada configuración](what_each_setting.md).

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

---

## 🔗 Relacionado {: #related }

- 📝 **[Variables de entorno](../configuration/index.md)** — La configuración que, en su lugar, está en el archivo `.env`
- 👥 **[Usuarios e invitaciones](../users/index.md)** — Las cuentas de la instancia, las invitaciones y los enlaces de restablecimiento de contraseña
- 👤 **[Preferencias del usuario](../../user/settings/preferences.md)** — Lo que cada usuario puede cambiar por sí mismo
- 🧑‍💻 Para desarrolladores: **[Sistema de configuración](../../developer/architecture/settings/index.md)**,
  **[Catálogo de cachés](../../developer/architecture/settings_cache.md)**,
  **[Planificador de datos de mercado](../../developer/backend/scheduler/index.md)** y
  **[Comprobaciones de configuración](../../developer/architecture/security/configuration-checks.md#configuration-checks)**
