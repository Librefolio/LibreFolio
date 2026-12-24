# ✉️ Cambio de dirección de email

## 📬 Cambios de correo electrónico verificados {: #email-change-verified }

Con el correo electrónico funcionando **y** una `LIBREFOLIO_PUBLIC_URL` utilizable ([Correos electrónicos con un enlace](public_url.md#public-url)) —la misma condición que **Correo electrónico** muestra como «enlaces listos»—, una dirección nueva escrita en [Perfil](../../user/settings/profile/email-change.md#email-change-verified) no cambia la cuenta. El cambio espera a un enlace enviado a la dirección nueva, y la cuenta conserva su dirección y sus sesiones hasta que se hace clic.

```mermaid
flowchart TD
    A["Nueva dirección guardada en Perfil,<br>con la contraseña actual"] --> B{"¿Correo electrónico y LIBREFOLIO_PUBLIC_URL<br>ambos utilizables?"}
    B -->|"no"| C["La dirección cambia de inmediato<br>(Cambios de dirección de correo electrónico, abajo)"]
    B -->|"sí"| D["Enlace de 24 horas a la dirección NUEVA,<br>aviso a la antigua"]
    D --> E{"El enlace se abre: la página lo comprueba,<br>antes de cualquier clic y sin gastarlo"}
    E -->|"ya no es válido"| X["Dice por qué de inmediato,<br>sin botón Confirmar"]
    E -->|"sin sesión iniciada"| F["Pide iniciar sesión<br>con la cuenta que lo solicitó"]
    E -->|"otra cuenta con sesión iniciada"| H["Dice que el enlace no es de esa cuenta;<br>su botón la cierra sesión y luego el inicio de sesión"]
    F -->|"sesión iniciada, de vuelta en la página"| E
    H -->|"sesión iniciada, de vuelta en la página"| E
    E -->|"sesión iniciada en esa cuenta"| R["El botón Confirmar"]
    R -->|"clic"| G["La dirección cambia, verificada;<br>este navegador sigue con la sesión iniciada,<br>las demás sesiones terminan"]
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class G ok
```

El administrador ve la cuenta marcada como **Cambio de correo pendiente** en la pestaña [Usuarios](../users/index.md), y puede revocar el enlace. Los correos de un cambio **completado** se envían cuando se confirma con el clic: consulta más abajo.

### 📧 Los dos correos {: #change-emails }

Una **confirmación** con el enlace a la dirección nueva, y un **aviso** «se solicitó un cambio» a la dirección que la cuenta tiene ahora, enviado después de la respuesta. Ambos abren con un simple «Hola:» y no dicen nada de la otra dirección; el aviso no tiene enlace.

La confirmación también escribe el enlace completo bajo su botón, para los programas de correo que eliminan enlaces de los botones.

### 🔗 El enlace {: #change-link }

24 horas, una vez. Se sustituye, nunca se acumula: una solicitud nueva, un «Enviar de nuevo» o una cancelación dejan válido solo el más reciente; un cambio o restablecimiento de contraseña, una desactivación o una revocación de un administrador ([Enlaces de cuenta](../users/account_links.md#account-links)) lo terminan.

### 👤 Quién puede confirmar {: #change-who-confirms }

Solo la cuenta que lo solicitó, con la sesión iniciada. En cuanto se abre el enlace, la página lo comprueba sin gastarlo:

- sin esa sesión, pide iniciar sesión;
- con la de otra cuenta, dice que el enlace no es de esa cuenta, nunca de quién es;
- un enlace que ya no es válido dice por qué a cualquiera.

Solo el clic en **Confirmar** cambia algo, así que un programa de correo que abre enlaces por sí mismo no confirma nada.

### 🚫 Una dirección ocupada {: #change-taken-address }

No se reserva mientras espera. Si otra cuenta la toma primero, el enlace deja de funcionar, y se rechaza un «Enviar de nuevo». La página se lo dice a esta cuenta al hacer clic en **Confirmar**: la comprobación al abrir no mira la dirección.

### 🚦 Límites {: #change-limits }

- **Por cuenta**: 5 correos de confirmación por hora, y «Enviar de nuevo» no antes de 60 segundos desde el último.
- **Por bandeja de entrada nueva**: 3 por hora, se escriba como se escriba la dirección ([Contraseñas olvidadas](forgot_password.md#forgot-password)).
- **Por bandeja de entrada antigua**: 3 avisos «se solicitó un cambio» por hora, aparte de los avisos de un cambio completado.
- El [límite por hora](../email/index.md) de la instancia.

Superado un límite, se rechaza la solicitud (`429`, con la espera) y no se escribe nada.

### ⚠️ Cuando el correo no sale {: #change-email-fails }

El rechazo o el silencio del servidor termina la solicitud: el enlace se revoca y nada espera (`502`); un límite agotado es un `429`. **Nunca** un fallback al cambio inmediato: eso se saltaría la comprobación. Los correos que no salieron no cuentan para ningún límite.

### 🏢 El propietario de una instancia gestionada {: #change-managed-owner }

Sin cambios: no puede cambiar su dirección desde Perfil, y el cambio del host se confirma con un enlace que recibe en la dirección nueva, sin necesidad de sesión ([Cambios de dirección de correo electrónico](#email-change-notice)).

Si el correo con ese enlace no salió, o el enlace caducó, quien gestiona el servidor envía uno nuevo con [`user owner-link`](../users/command_line/owner_link.md#owner-link). El enlace nunca está en el registro.

---

## 🔔 Cambios de dirección de correo electrónico {: #email-change-notice }

Cuando la dirección de correo electrónico de una cuenta ha cambiado, en [Perfil](../../user/settings/profile/index.md), LibreFolio escribe dos correos breves, en el idioma de la cuenta: un **aviso** a la dirección que la cuenta tenía **antes**, y una **confirmación** a la **nueva** dirección, que ahora es la de la cuenta. Cuando el cambio esperó una [confirmación](#email-change-verified), estos dos salen una vez que se hace clic.

```mermaid
---
config:
  layout: elk
---
flowchart TD
    CH["Cambio de dirección de correo electrónico<br>en Perfil"] --> OK["El cambio se realiza:<br>la respuesta nunca espera al correo"]
    OK --> CASE{"¿Solo cambiaron las mayúsculas<br>de las letras A a Z?"}
    CASE -->|"sí: no es un cambio"| SKIP["Sin aviso"]
    CASE -->|"no"| LIM{"¿3 cambios por hora<br>para la cuenta superados?"}
    LIM -->|"sí"| SKIP
    LIM -->|"no"| EN{"¿Correo electrónico activado?"}
    EN -->|"no"| LOG["Nada: una línea informativa<br>en el registro, no una advertencia"]
    EN -->|"sí"| SEND["Aviso a la dirección antigua,<br>en el idioma de la cuenta"]
    SEND --> NEW["Confirmación a la dirección nueva,<br>en el idioma de la cuenta"]
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class SEND,NEW ok
```

| | El aviso y la confirmación |
| --- | --- |
| **Destinatarios** | El aviso a la dirección antigua, luego la confirmación a la nueva. Cada uno va por su cuenta: si uno no puede salir, el otro sí sale, y ninguno deshace el cambio. |
| **Lo que no dicen** | El aviso no muestra nada de la dirección nueva, ni siquiera el dominio; la confirmación, nada de la antigua. Ninguno tiene el nombre de usuario: ambos abren con un simple «Hola:» ([Notas de seguridad](../email_troubleshooting/security.md#security)). |
| **Lo que dice el aviso** | Que la dirección cambió. Si el propietario no hizo el cambio, puede que alguien esté usando su cuenta: debe cambiar la contraseña de inmediato si aún puede, y avisarte. Sin enlace. |
| **Lo que dice la confirmación** | Que esta dirección es ahora la de la cuenta: inicia sesión con ella y recibe allí sus correos. A quien no tiene cuenta en la instancia se le dice que alguien escribió la dirección por error, y que te avise. Sin enlace. |
| **Nombre de la instancia** | El host de `LIBREFOLIO_PUBLIC_URL`, con su puerto si lo tiene, o «LibreFolio» cuando la variable no está configurada o no se puede usar: sin enlace, el aviso no lo necesita. |
| **Límite por hora** | Cuenta como cualquier correo. |
| **3 por hora por cuenta y por bandeja de entrada** | 3 cambios con correos por hora por cuenta, y 3 correos por hora por bandeja de entrada, se escriba como se escriba su dirección ([Contraseñas olvidadas](forgot_password.md#forgot-password)). Una bandeja de entrada que supera su límite no recibe nada, la otra dirección sigue recibiendo su correo. Sin estos límites, una cuenta podría apuntar su correo a cualquier dirección y cambiarla de nuevo, para hacer que tu instancia escriba allí. |
| **Mayúsculas** | `Anna@example.com` por `anna@example.com` no es un cambio de dirección: no sale ningún correo. Las letras acentuadas cuentan como diferentes: `Émile@example.com` por `émile@example.com` es un cambio, con su aviso. |
