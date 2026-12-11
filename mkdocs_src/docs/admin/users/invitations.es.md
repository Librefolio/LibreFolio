# ✉️ Invitaciones {: #invitations }

Una invitación es un enlace que permite a una persona crear su propia cuenta, con el nombre de usuario, el correo electrónico y la contraseña que elija. Tú lo creas y tú se lo entregas.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="users-invite-link" alt="Un enlace de invitación recién creado"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## ➕ Invitar a alguien {: #invite-someone }

**Dónde:** **Usuarios**, botón **Invitar**. En el servidor: `pipenv run ./dev.py user invite` ([línea de comandos](command_line/index.md)).

1. Haz clic en **Invitar**.

2. Opcional: escribe su dirección en **Correo electrónico (opcional)**.

    Solo sirve para anotar para quién es la invitación: el enlace funciona para quien lo abra. La lista de invitaciones muestra esa dirección y el formulario de registro se rellena a partir de ella, pero se puede editar.

3. Marca **Administrador** si la nueva cuenta debe gestionar la instancia.

4. Haz clic en **Crear el enlace**.

    *Comparte este enlace: funciona una vez, durante 7 días.* Comprueba la [dirección del servidor](share_link.md#server-address), haz clic en **Copiar** y envía el enlace tú mismo (mensaje o correo electrónico), o deja que LibreFolio lo envíe: [Enviar por correo electrónico](share_link.md#send-by-email).

5. Haz clic en **Listo**.

    La invitación aparece en [Enlaces de cuenta](account_links.md#account-links). La persona abre el enlace y crea la cuenta con el nombre de usuario, el correo electrónico y la contraseña que elija: [Primeros pasos](../../user/getting-started/index.md) muestra lo que ve.

---

## 📌 Conviene saber {: #invitation-rules }

- 🔗 El enlace se muestra solo una vez, cuando lo creas. Si se pierde, revoca la invitación y crea una nueva.
- 📏 Una invitación ocupa una plaza desde que la creas hasta que se usa, se revoca o caduca; la cuenta que crea ocupa después esa plaza.
- 🔤 Una dirección de correo electrónico pertenece a una sola cuenta, sin importar las mayúsculas y minúsculas (`Anna@example.com` es `anna@example.com`), pero solo las letras A a Z se comparan así: `Émile@example.com` y `émile@example.com` son dos direcciones diferentes.
