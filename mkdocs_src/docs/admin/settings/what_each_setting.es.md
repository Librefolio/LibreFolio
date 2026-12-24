# 📋 Qué hace cada configuración {: #what-each-setting-does }

**Dónde:** la categoría indicada de la pestaña **Configuración global**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="global-settings" alt="Configuración global, pestaña bloqueada: las categorías a la izquierda, cada ajuste con su valor, luego el estado del planificador, su planificación y las cachés del servidor"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**En el archivo `.env`**, dos variables deciden, si están definidas, solo hasta que guardes la configuración por primera vez: desde el primer guardado, prevalece tu valor, incluso cuando vuelve a ser el predeterminado (`EUR`, `en`). Consulta [Variables de entorno](../configuration_accounts/sign_ups.md#accounts).

```env
LIBREFOLIO_DEFAULT_CURRENCY=EUR
LIBREFOLIO_DEFAULT_LANGUAGE=en
```

Los usuarios nuevos parten de los tres valores predeterminados: la [Configuración de bienvenida](../../user/getting-started/welcome.md#welcome-setup) muestra el idioma y la moneda ya rellenados. Cambiar un valor predeterminado más adelante no afecta a las [Preferencias](../../user/settings/preferences.md) de los usuarios existentes.

## ⏳ Duración de la sesión {: #setting-session-duration }

Cuánto tiempo permanecen los usuarios con la sesión iniciada. Redúcela en dispositivos compartidos. Un nuevo valor se aplica desde el siguiente inicio de sesión de cada usuario. Quien entra desde un [proveedor](../configuration_accounts/sso.md#sso) permanece 24 horas como máximo.

**Dónde**: ⏳ Sesión · **Valor predeterminado**: 24 horas.

## 🛡️ Registro {: #setting-registration }

Quién puede crear una cuenta: **Abierto**, **Por invitación** o **Cerrado**. **Abierto** permite entrar a cualquiera que llegue a la página de inicio de sesión: evítalo si se puede acceder a la instancia desde internet. Modos, advertencia y `LIBREFOLIO_REGISTRATION`: [Quién puede registrarse](registration.md#registration).

**Dónde**: 🛡️ Seguridad · **Valor predeterminado**: Por invitación.

## 🛡️ Acceso con contraseña {: #setting-password-sign-in }

Quién puede entrar con una contraseña de LibreFolio: **Todos**, **Solo administradores** o **Nadie**. Solo se muestra con un proveedor de acceso definido. Lo que cuesta cada opción, y cómo volver a entrar: [Reservar o desactivar la contraseña](../configuration_accounts/password_login.md#password-login).

**Dónde**: 🛡️ Seguridad · **Valor predeterminado**: Todos.

## 🛡️ Requerir verificación por correo electrónico {: #setting-require-email-verification }

Las cuentas nuevas deben abrir un enlace enviado a su dirección antes de poder iniciar sesión; la primera cuenta nunca espera y las cuentas existentes no se ven afectadas. Solo se activa mientras el correo electrónico funciona y se puede usar `LIBREFOLIO_PUBLIC_URL`: hasta entonces, el interruptor está deshabilitado. Consulta [Verificación por correo electrónico](../email_flows/verification.md#verification).

**Dónde**: 🛡️ Seguridad · **Valor predeterminado**: Desactivado.

## 🔄 Planificador habilitado {: #setting-scheduler-enabled }

Activa o desactiva las actualizaciones automáticas de precios y tipos de cambio, y la lectura semanal del perfil de los activos: [Planificador de datos de mercado](scheduler.md#market-data-scheduler).

**Dónde**: 🔄 Tarea de actualización · **Valor predeterminado**: Activado.

## 🔄 Comprobar si hay una nueva versión {: #setting-check-for-a-new-version }

Cuando un administrador abre LibreFolio, el servidor pide a GitHub la última versión y guarda la respuesta durante una hora. Si está desactivado, no se pide nada hasta que un administrador haga clic en **Buscar actualizaciones** en el registro de cambios. Ver [Notificaciones de actualización](../index.md#update-notifications).

En una instancia `managed` está desactivado y bloqueado: de las actualizaciones se encarga el proveedor de alojamiento.

**Dónde**: 🔄 Tarea de actualización · **Valor predeterminado**: Activado.

## 🧠 Tamaño máximo de archivo para cargar {: #setting-max-file-upload-size }

El archivo más grande que los usuarios pueden cargar, incluidos los informes del bróker. Auméntalo si se rechaza una exportación grande.

**Dónde**: 🧠 Memoria · **Valor predeterminado**: 10 MB.

## 🧠 Espacio total de LibreFolio (MB) {: #setting-librefolio-total-space-mb }

El máximo de megabytes que puede ocupar la instancia: es la referencia con la que se dibuja la barra de espacio de **Archivos**. `0` significa sin límite: entonces la barra muestra el disco. El mismo campo está debajo de esa barra, en **Avanzado**.

`LIBREFOLIO_STORAGE_LIMIT_MB`, cuando está definida, tiene prioridad y lo bloquea: el campo es de solo lectura e indica que lo establece quien aloja la instancia ([Variables de entorno](../configuration/backup_space.md#librefolio-storage-limit-mb)).

**Abrir la configuración**, ante un rechazo por el límite, abre esta pestaña con la fila resaltada; la pestaña permanece bloqueada. Consulta [La barra de espacio](../backup_restore/space.md#space-used).

**Dónde**: 🧠 Memoria · **Valor predeterminado**: `0`, sin límite.

## 🌍 Moneda predeterminada {: #setting-default-currency }

La moneda con la que los usuarios nuevos registran sus datos. Antes del primer guardado, decide `LIBREFOLIO_DEFAULT_CURRENCY` (más arriba).

**Dónde**: 🌍 Valores predeterminados · **Valor predeterminado**: `EUR`.

## 🌍 Idioma predeterminado {: #setting-default-language }

🇬🇧 `en`, 🇮🇹 `it`, 🇫🇷 `fr` o 🇪🇸 `es`. También es el idioma de los correos electrónicos enviados a personas que aún no tienen cuenta. Antes del primer guardado, decide `LIBREFOLIO_DEFAULT_LANGUAGE` (más arriba).

**Dónde**: 🌍 Valores predeterminados · **Valor predeterminado**: `en`.

## 🌍 Tema predeterminado {: #setting-default-theme }

☀️ `light`, 🌙 `dark` o 🖥️ `auto`, que sigue al dispositivo. Se aplica a cada usuario que no haya elegido un tema propio, no solo a los usuarios nuevos; un cambio les llega en su siguiente inicio de sesión.

**Dónde**: 🌍 Valores predeterminados · **Valor predeterminado**: `auto`.

## 🌍 Forma de línea predeterminada de los gráficos {: #setting-default-chart-line-shape }

`segments`, `steps` o `spline` (curva suave). Se aplica a cada usuario que no haya elegido una forma de línea propia; un cambio les llega en su siguiente carga de página.

**Dónde**: 🌍 Valores predeterminados · **Valor predeterminado**: `segments`.
