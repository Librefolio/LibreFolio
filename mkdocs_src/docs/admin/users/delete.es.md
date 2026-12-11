# 🗑️ Eliminar una cuenta {: #delete }

**Dónde:** en la fila de la cuenta, botón **Eliminar**. Para un administrador, primero **Quitar administrador**; no para el administrador inicial [esperando su enlace de configuración](waiting.md#cancel-setup), al que eliminas directamente. La línea de comandos no elimina cuentas.

La eliminación sigue la misma regla que eliminar la propia cuenta ([Perfil](../../user/settings/profile/index.md)):

1. Para una cuenta activa, el diálogo ofrece primero **Desactivar** como alternativa.

    Conserva todos los brókers y transacciones y se puede deshacer; la cuenta simplemente deja de iniciar sesión.

2. El diálogo muestra qué se llevaría la eliminación:

    - **Se eliminan, con todas sus transacciones y archivos**: los brókers de los que la cuenta es la única propietaria, cada uno con su número de transacciones. También se eliminan para los usuarios con los que los compartía. Si no hay ninguno: *No se elimina ningún bróker*;
    - **Brókers compartidos que se conservan (solo se pierde el acceso)**: los demás brókers que la cuenta puede abrir, con su rol en cada uno;
    - un aviso cuando las transacciones en otros brókers son mitades de transferencias con los brókers eliminados: se conservan, sin la otra mitad. Una transferencia recibida pasa a ser un ajuste por su coste; una transferencia enviada a uno de esos brókers, un ajuste que saca los activos del bróker que los envió, sin valor: su coste cuenta como una pérdida realizada en ese bróker ([Editar o eliminar un bróker](../../user/brokers/index.md)).

3. Escribe el nombre de usuario de la cuenta y haz clic en **Eliminar permanentemente**.

    La cuenta, su configuración y los brókers indicados se eliminan de inmediato.

!!! danger "Eliminar una cuenta no se puede deshacer"

    Quien tenga la sesión iniciada con esa cuenta perderá la sesión en la siguiente solicitud. Si la eliminación falla por un motivo técnico, no se elimina nada. Si el diálogo no puede cargar qué se llevaría la eliminación, no te deja eliminar: ciérralo e inténtalo de nuevo.

Cómo funciona la regla: [Eliminar una cuenta](../../developer/architecture/access_control/account_deletion.md#admin-account-deletion), para desarrolladores.
