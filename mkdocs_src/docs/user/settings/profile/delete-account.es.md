# 🗑️ Eliminar cuenta

El botón **Eliminar cuenta** de la pestaña [Perfil](index.md) elimina tu cuenta y su configuración de forma definitiva.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="delete-account-modal"
         alt="El diálogo Eliminar cuenta sobre la pestaña Perfil: la lista de brókers eliminados con todas sus transacciones y archivos, cada uno con su número de transacciones, la lista de brókers compartidos que se conservan con tu rol en cada uno, el campo para escribir tu nombre de usuario y los botones Cancelar y Eliminar definitivamente">
</div>

1. Haz clic en **Eliminar cuenta**. El diálogo muestra qué conlleva tu eliminación.
2. Escribe tu **nombre de usuario**.
3. Haz clic en **Eliminar definitivamente**: se ejecuta al instante, se cierra tu sesión y se te redirige a la página de inicio de sesión.

!!! warning "Irreversible"

    La eliminación de tu cuenta no se puede deshacer. Si eres el **único administrador activo** de la instancia, la
    eliminación se rechaza: primero convierte otra cuenta en administrador, desde la pestaña
    [Usuarios](../../../admin/users/index.md).

---

## 🏦 Qué ocurre con tus brókers {: #brokers }

Tus brókers siguen la misma regla que [abandonar un bróker compartido](../../brokers/sharing.md). El diálogo los lista antes
de que confirmes:

- **Eliminados, con todas sus transacciones y archivos**: los brókers de los que eres el **único propietario**, cada uno con su número
  de transacciones. Sus informes importados también se eliminan, y dejan de estar disponibles para los usuarios con los que los compartiste. Si no
  hay ninguno, el diálogo indica *No se elimina ningún bróker.*
- **Brókers compartidos que se conservan (solo se pierde el acceso)**: cualquier otro bróker que puedas abrir, con tu rol en él.
- **Un aviso** cuando hay transacciones en otros brókers que son la mitad de transferencias con los brókers que se eliminan: se conservan,
  sin su otra mitad.

??? info "Una transferencia que pierde su otra mitad"

    Una transferencia recibida se convierte en un ajuste por su coste. Una transferencia enviada a un bróker eliminado se convierte en un ajuste
    que saca los activos del bróker que los envió, sin valor: su coste se contabiliza como una pérdida realizada
    allí (consulta [Editar o eliminar un bróker](../../brokers/index.md)).

Si el diálogo no puede cargar esa lista, no te permite eliminar: ciérralo e inténtalo de nuevo. Si la eliminación falla por un
motivo técnico, no se elimina nada.

---

## 🔗 Relacionado

- 🤝 **[Compartir brókers](../../brokers/sharing.md)** — propietarios, roles y abandonar un bróker compartido
