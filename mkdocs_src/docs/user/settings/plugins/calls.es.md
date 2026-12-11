# 📊 Llamadas y sus límites {: #calls }

Todo plugin que llama a un servicio externo tiene un bloque **Llamadas** en su formulario, después de su propia configuración: cuántas llamadas ha hecho este LibreFolio a ese servicio y cuántas puede hacer.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="plugin-group-coingecko"
         alt="La tarjeta de la cuenta de CoinGecko vista por un administrador: bajo su clave de API y Plan, el bloque Llamadas con las casillas Minuto, Hora, Día, Semana y Mes, cada una con 0 llamadas y un campo Sin límite editable">
</div>

Cada casilla cuenta las llamadas de su ventana actual, junto a su límite: *412 / 2.000*, o solo las llamadas y
*Sin límite*.

---

## 🕛 Ventanas de calendario, en UTC {: #windows }

El día vuelve a empezar a las 00:00 UTC, la semana el lunes y el mes el día 1: una ventana es un día natural, no las
últimas 24 horas. Los recuentos se leen al abrir la página y después de guardar: recarga la página para ver los más recientes.

---

## ✏️ Establecer un límite {: #set-a-limit }

Los límites son parámetros de configuración de toda la instancia: solo un administrador los cambia. Los demás usuarios los ven en modo de solo lectura, con
*Solo un administrador puede cambiar los límites.*

1. Escribe un número entero en una casilla. Una casilla vacía significa que no hay límite; **0** detiene el plugin y no se realiza ninguna llamada hasta que un administrador cambie ese valor.
2. Haz clic en **Guardar** del formulario.

!!! example "Un límite diario"

    Estableces **Día** en *2.000*. En la llamada número 2.000 del día, la casilla se vuelve ámbar, con *Límite diario
    alcanzado: 2.000 de 2.000. Se reanuda el 18 de noviembre a las 00:00 UTC.* No se realiza ninguna llamada a ese
    servicio hasta la medianoche UTC; después, las llamadas se reanudan por sí solas.

    Las líneas del minuto y de la hora solo indican la hora.

---

## 🔒 Límites establecidos en otro lugar {: #limits-elsewhere }

- **Definido por el servidor**: la casilla muestra su valor con un candado y, bajo las casillas, *Mes — Definido por el servidor*
  ([Definido por el servidor](personal-and-instance.md#set-by-the-server)).
- **Una variable del servidor con un valor no válido** detiene el plugin: el formulario lo indica en su parte superior, en rojo, y la casilla muestra
  *valor no válido*. La variable debe contener un número entero igual o mayor que 0, o no tener valor: un administrador la corrige en el
  servidor.
- **Un servicio alojado** puede establecer los límites por sí mismo: el bloque entonces muestra solo los recuentos, y *Límite de instancia alcanzado:
  se reanuda …* cuando una ventana está llena.

---

## 🤝 Una cuenta compartida por varios plugins {: #shared-account }

Las llamadas de todos los plugins que usan una cuenta compartida, como la de CoinGecko, se contabilizan en la cuenta. Por eso el bloque
**Llamadas** está en la tarjeta de la cuenta, bajo **Compartidos**. El formulario de cada plugin dice *Sus llamadas se contabilizan en CoinGecko: el contador
y los límites están ahí.*, y **Abrir** muestra esa tarjeta en pantalla.

---

## 🔗 Relacionado {: #related }

- 🔑 **[Obtener y establecer la clave de CoinGecko](../coingecko-key.md)** — La cuenta compartida y su plan
- 🛠️ **[Configuración de plugins para administradores](../../../admin/configuration_secrets/plugin_settings.md#plugin-settings)** — Las variables que establecen los límites
