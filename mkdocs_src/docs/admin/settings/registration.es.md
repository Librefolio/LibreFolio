# 🚪 Quién puede registrarse {: #registration }

**Dónde:** **Configuración global › Seguridad › Registro**, o la pestaña [Usuarios](../users/places.md#registration), junto a **Invitar**: allí el modo se guarda de inmediato, y solo se pregunta antes para **Abierto**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="users-registration" alt="La parte superior de la pestaña Usuarios, con el selector Registro abierto en sus tres modos"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

| Modo | Quién puede crear una cuenta |
|---|---|
| 🌐 **Abierto** | Cualquiera que llegue a la página de inicio de sesión, con **Regístrate aquí**. |
| ✉️ **Por invitación** (predeterminado) | Solo las personas con un enlace de invitación. Crea un enlace por persona desde la pestaña [Usuarios](../users/invitations.md#invitations) o desde la [línea de comandos](../users/command_line/invite.md#invite), y envíalo. La página de inicio de sesión no muestra **Regístrate aquí**. |
| 🔒 **Cerrado** | Nadie, ni siquiera con un enlace de invitación. La página de inicio de sesión no muestra **Regístrate aquí**. |

- 👑 La primera cuenta de una instancia nueva siempre se puede crear, sea cual sea el modo: consulta la advertencia de más abajo.
- 🆕 Una instancia nueva empieza en **Por invitación**.
- ✉️ Un enlace de invitación funciona una vez, durante 7 días, y puede hacer que la nueva cuenta sea administradora. Con **Abierto**, nadie necesita uno, pero un enlace sigue otorgando su rol.
- 💻 Sea cual sea el modo, la [línea de comandos](../cli_tools/index.md) puede crear cuentas con `user create`.
- 📏 Con un límite de usuarios, nadie puede registrarse sin una invitación una vez que la instancia está llena: [Cuando la instancia está llena](../configuration_accounts/user_limit.md#user-limit).
- 🪪 Con un [proveedor de acceso](../configuration_accounts/sso.md#sso), el modo vale también para sus personas, y la primera cuenta de una instancia nueva puede venir de allí. **Abierto** deja entrar a cualquiera que tenga una cuenta en el proveedor: con uno público, a todo el mundo ([Quién entra desde el proveedor](../configuration_accounts/sso_people.md#first-sign-in)).
- 🔒 **En el archivo `.env`**, `LIBREFOLIO_REGISTRATION` fija el modo: el campo lo muestra en ambos lugares, no se puede cambiar y dice *Establecido en el servidor por LIBREFOLIO_REGISTRATION: cámbialo allí*. **Restablecer todo a los valores predeterminados** no lo toca. Consulta [Cuentas y registros](../configuration_accounts/sign_ups.md#accounts).

??? info "Datos de una versión anterior"

    Una instancia actualizada desde una versión anterior conserva el modo que tenía, y su interruptor **Habilitar registro** pasa a **Abierto** si estaba activado, y a **Cerrado** si estaba desactivado. Una instancia en **Abierto** permanece así hasta que lo cambies (**Restablecer al valor predeterminado** propone **Por invitación**): cuando todos tengan una cuenta, elige **Por invitación** o **Cerrado**.

!!! warning "🆕 Una instancia nueva: crea tu cuenta primero"

    Hasta que exista la primera cuenta, cualquiera que llegue a la página de inicio de sesión puede crearla con **Regístrate aquí**, sea cual sea el modo, incluido `LIBREFOLIO_REGISTRATION`, y esa cuenta pasa a ser la administradora.

    Regístrate en cuanto el servidor esté en marcha, antes de hacerlo accesible desde internet. A partir de la segunda cuenta, se aplica el modo: con **Por invitación**, el valor predeterminado, la página de inicio de sesión ya no muestra **Regístrate aquí**.

    O crea el primer administrador **en la terminal del servidor**, sin navegador ([línea de comandos](../cli_tools/index.md)):

    ```bash
    pipenv run ./dev.py user create <username> <email> <password>
    ```

    Con Docker: `docker compose exec librefolio python dev.py user create <username> <email> <password>`.

    O define `LIBREFOLIO_ADMIN_EMAIL` **en el archivo `.env`** antes del primer inicio: LibreFolio crea el administrador por sí mismo, con un enlace de configuración para ti, y nadie puede registrarse en su lugar ([El administrador inicial](../configuration_accounts/initial_admin.md#initial-admin)).

---

## 📢 La advertencia de registro abierto {: #open-registration-warning }

Mientras **Registro** está en **Abierto**, un administrador que abra LibreFolio en una dirección fuera de la red local lee, encima de las páginas de la aplicación:

*El registro está abierto y se puede acceder a esta instancia desde fuera de tu red local: cualquiera que la encuentre puede crear una cuenta.*

Su enlace, **Cambiar quién puede registrarse**, abre **Configuración › Administración › Configuración global**. Cuando `LIBREFOLIO_REGISTRATION` fija el modo, la advertencia nombra esa variable en su lugar y no tiene enlace: solo la configuración del servidor (archivo `.env`) puede cambiarlo ([Cuentas y registros](../configuration_accounts/sign_ups.md#accounts)).

- 👑 Solo los administradores la ven.
- 🌐 Tu navegador decide, a partir del nombre o la dirección IP de la barra de direcciones (el puerto no importa). No se envía nada al servidor ni se comprueba si realmente se puede acceder a la instancia desde internet. Estas cuentan como locales, sin advertencia:
    - `localhost` y todos los nombres que terminan en `.localhost`;
    - un nombre sin punto, como `nas`, y todos los nombres que terminan en `.local`, `.lan`, `.home.arpa` o `.internal`;
    - las direcciones IPv4 de `127.0.0.0/8`, `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16` y `100.64.0.0/10` (NAT de nivel de operador, el rango en el que Tailscale numera sus dispositivos);
    - la dirección IPv6 `::1` y las de `fc00::/7` y `fe80::/10`; una dirección IPv4 escrita como IPv6, como `::ffff:192.168.1.10`, cuenta como la dirección IPv4 que contiene.

    Las mayúsculas y un punto final no cambian nada. Cualquier otra dirección cuenta como externa, incluidos los nombres de Tailscale que terminan en `.ts.net`: Tailscale Funnel puede publicarlos en internet.
- ✖️ El botón de cerrar la oculta hasta que la página se vuelva a cargar.
- 🔄 Desaparece en cuanto el modo deja de ser **Abierto**: guardar **Registro** la actualiza de inmediato.
- 🛡️ La pestaña [Seguridad](security_tab.md#security-tab) enumera la misma advertencia entre sus hallazgos mientras se mantenga, incluso después de que la hayas cerrado.

Cómo lo decide, para desarrolladores: [La advertencia de registro abierto](../../developer/architecture/security/endpoints.md#open-registration-warning).
