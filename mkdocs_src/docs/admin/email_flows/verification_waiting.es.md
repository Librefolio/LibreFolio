# ⏳ Cuentas en espera {: #verification-waiting }

Una cuenta creada desde la página de registro mientras **Requerir verificación de correo electrónico** está activado espera hasta que su propietario abre el enlace que se le envió: hasta entonces no puede iniciar sesión ([quién espera](verification.md#verification)). Cómo pasa a estar activa, o cómo rechazarla:

**Hacia Activa:**

```mermaid
flowchart TD
    W["En espera, enlace válido<br>(lugar ocupado)"] -->|"clic en Confirmar"| A["Activa"]
    W -->|"Reactivar, o user activate"| A
    W -->|"24 horas: el enlace caduca"| E["En espera, enlace caducado<br>(lugar libre)"]
    E -->|"Enviar el enlace de nuevo"| W
    E -->|"Reactivar, o user activate"| A
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class A ok
```

**Para rechazarla:**

```mermaid
flowchart TD
    W["En espera, enlace válido<br>(lugar ocupado)"] -->|"Eliminar"| D["Eliminada"]
    E["En espera, enlace caducado<br>(lugar libre)"] -->|"Eliminar"| D
    W -->|"desactivación por el usuario, o<br>PATCH is_active false"| X["Desactivada:<br>enlaces desactivados, lugar libre"]
    E -->|"desactivación por el usuario, o<br>PATCH is_active false"| X
```

**Dónde:** en **Configuración › Administración › Usuarios**, una cuenta en espera muestra la insignia **Esperando verificación**, no **Desactivada**, incluso después de que su enlace haya caducado.
Pasa el cursor sobre la insignia, o abre la fila, para ver la indicación: el propietario aún no ha abierto el enlace, iniciar sesión ofrece uno nuevo, y **Reactivar** deja entrar a la cuenta de inmediato.

| Paso | Hechos que el diagrama no dice |
| --- | --- |
| El lugar del límite de usuarios (`LIBREFOLIO_MAX_USERS`) | Se ocupa como si fuera una invitación abierta. El lugar vuelve a estar libre cuando caduca el último enlace enviado, 24 horas después; en una instancia llena, **Enviar el enlace de nuevo** le dice al propietario que te lo pida. |
| **Reactivar** ([Cuentas en espera de su correo](../users/waiting.md#waiting)), o `user activate` en la [línea de comandos](../cli_tools/index.md) | Deja entrar a la cuenta sin el correo: puede iniciar sesión de inmediato, y los enlaces ya enviados dejan de funcionar. Mientras el enlace es válido, el lugar ya está contado, así que **Reactivar** funciona incluso en una instancia llena y `user activate` no imprime ninguna advertencia de límite. Una vez caducado el enlace, se necesita un lugar libre, como para cualquier cuenta desactivada. |
| **Eliminar** ([Eliminar una cuenta](../users/delete.md#delete)) | Para rechazarla. La propia pestaña Usuarios no ofrece **Desactivar** para una cuenta que no está activa: allí, **Eliminar** es la forma. |
| `user deactivate` en la línea de comandos, o la API de administrador con `is_active: false` | Para rechazarla. Desactivada, deja de esperar: sus enlaces dejan de funcionar, su lugar queda libre, su fila muestra **Desactivada** desde entonces, e iniciar sesión le dice al propietario que la cuenta está deshabilitada. |

El endpoint de la API de administrador:

```text
PATCH /api/v1/users/{id}
```
