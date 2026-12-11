# 🗑️ Eliminar cuenta

El botón **Eliminar cuenta** elimina de forma permanente tu cuenta y su configuración. Su diálogo muestra primero qué se llevaría consigo la eliminación y luego te pide que escribas tu **nombre de usuario**. **Eliminar permanentemente** actúa de inmediato: se cierra tu sesión y vuelves a la página de inicio de sesión.

Tus brókers siguen la misma regla que [abandonar un bróker compartido](../../brokers/sharing.md), y el diálogo los enumera antes de que confirmes:

- **Eliminados, con todas sus transacciones y archivos**: los brókers de los que eres el **único propietario**, cada uno con su número de transacciones. Sus archivos de informes importados también se eliminan, y desaparecen también para los usuarios con quienes los compartiste. Si no hay ninguno, el diálogo indica *No se elimina ningún bróker*;
- **Brókers compartidos que se mantienen (solo se pierde el acceso)**: todos los demás brókers que puedes abrir, con tu rol en cada uno. Se mantienen para sus otros usuarios: solo se elimina tu acceso;
- un aviso cuando las transacciones de otros brókers son mitades de transferencias con los brókers que se eliminan: permanecen, sin su otra mitad. Una transferencia recibida se convierte en un ajuste por su coste, y una transferencia enviada a uno de esos brókers, en un ajuste que saca los activos del bróker que los envió, sin valor: su coste cuenta allí como una pérdida realizada (consulta [Editar o eliminar un bróker](../../brokers/index.md)).

Si el diálogo no puede cargar esa lista, no te permite eliminar: ciérralo e inténtalo de nuevo. Si la eliminación falla por un motivo técnico, no se elimina nada.

!!! warning "Irreversible"

    La eliminación de tu cuenta no se puede deshacer. Si eres el **único administrador activo** de la instancia, la eliminación se rechaza: primero haz que otra cuenta sea administradora, desde la pestaña [Usuarios](../../../admin/users/index.md).
