# <img src="https://www.banxico.org.mx/favicon.ico" alt=""> Banco de México (BANXICO)

El proveedor **Banco de México (BANXICO)** obtiene los tipos de cambio oficiales del banco central de México, cotizados frente al peso mexicano (MXN). Su principal valor es el **FIX**, el tipo de cambio oficial dólar estadounidense / peso usado en México, con historial desde 1991. Requiere un token de API gratuito del banco: [ver más abajo](#token).

## 📊 Capacidades

- ✅ **Precio actual**: tipo de cambio diario, actualizado cada día bancario mexicano
- ✅ **Historial**: USD desde el 12 de noviembre de 1991; EUR, JPY, GBP, CNY y el SDR desde el 31 de julio de 2018
- ❌ **Búsqueda**: no hay búsqueda de activos (solo tipos de cambio de divisas)

## 🔧 Especificaciones

- **Moneda base**: MXN 🇲🇽
- **Frecuencia de actualización**: cada día bancario mexicano; el FIX se determina a las 12:00, hora de la Ciudad de México
- **Clave API**: obligatoria (gratuita): [Obtener el token de API](#token)

## 💰 Monedas compatibles

Una lista fija de seis monedas, todas cotizadas frente al MXN:

- **USD** 🇺🇸: el **FIX** oficial, desde 1991
- **EUR** 🇪🇺, **JPY** 🇯🇵, **GBP** 🇬🇧, **CNY** 🇨🇳 y **XDR** (el Derecho Especial de Giro del FMI): cotizaciones diarias, desde 2018

## 📝 Notas importantes

- **Formato de las cotizaciones**: los tipos de cambio se expresan en MXN por una unidad de la moneda extranjera. LibreFolio normaliza el tipo de cambio internamente.
- **Qué cotización del dólar**: el USD es el FIX, determinado a las 12:00, hora de la Ciudad de México, de cada día bancario y fechado ese día, no el día en que lo publica el Diario Oficial (DOF). Las rutas que usan BANXICO lo muestran como una nota ℹ️.
- **Pasos del JPY**: el yen se publica con cuatro decimales (por ejemplo, 0,1160 MXN), por lo que su tipo de cambio se mueve en pasos de aproximadamente el 0,1 %.
- **Días festivos**: no hay tipo de cambio en los días festivos bancarios mexicanos.
- **Fuente**: las condiciones de uso del banco («Salvedad de uso») permiten reutilizar sus datos si se citan la fuente y la dirección web del banco. La descripción del proveedor así lo hace: «Fuente: Banco de México (banxico.org.mx)».

## 🔑 Cómo obtener el token de API {: #token }

El servicio de datos del banco solicita un token, y es gratuito.

1. Abre la página de token del banco: [banxico.org.mx/SieAPIRest/service/v1/token](https://www.banxico.org.mx/SieAPIRest/service/v1/token).
2. En «Solicitar token», escribe el código de seguridad de la imagen y solicita el token: la página lo muestra, una cadena de 64 caracteres. Mantenlo privado: es tuyo.
3. Un **administrador** de tu LibreFolio lo configura, de cualquiera de estas dos formas:
    - en la configuración de plugins de la instancia, para el proveedor de FX **BANXICO**, el campo **Token de la API**;
    - o con la variable de entorno `LIBREFOLIO_PLUGIN_FX_BANXICO_TOKEN`, que entonces **bloquea** el campo.

   Cómo funcionan la configuración de plugins y las variables: [Configuración de plugins](../../settings/plugins/index.md) (manual de usuario) y [Configuración de plugins](../../../admin/configuration_secrets/plugin_settings.md#plugin-settings) (administrador). El token es un [secreto](../../settings/plugins/secrets.md#secrets).

Mientras no se configure el token, BANXICO está [pendiente de configurar](../../settings/plugins/status.md#configured): en la ventana de la ruta de un par FX
(por ejemplo, MXN → USD) su ruta aparece atenuada y, al hacer clic en ella, se indica que falta el token de API de Banxico; el
botón **Configurar** que se muestra allí al administrador abre el mismo campo **Token de la API**. La sincronización no llama al banco.

El banco limita cada token a 200 solicitudes cada 5 minutos y a 10 000 al día; LibreFolio realiza una solicitud por actualización, muy por debajo de ese límite.
