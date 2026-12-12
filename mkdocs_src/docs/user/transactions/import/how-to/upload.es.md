# 📤 Paso 1: Subir

Arrastra tus informes al asistente, o haz clic para elegirlos (CSV, XLSX o XLS), y asigna cada uno a su bróker — o todos a la vez con **Asignar bróker para las cargas**. Un bróker que falte se puede crear desde la misma lista (**Crear nuevo**).

- Todos los informes que subes se conservan: para reutilizar uno, omite este paso con **Siguiente: Seleccionar archivos**.
- Para sacar archivos de la lista antes de subirlos, márcalos: la barra sobre la tabla muestra **Quitar** con el número de archivos que saca.
- Cuando una cuenta llega en varias exportaciones (p. ej., [Danske Bank](../danske-bank/index.md)), súbelas juntas: si falta una, el asistente se queda aquí y la nombra.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-step1" alt="Paso 1 del asistente: Subir" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

## 🧭 Un archivo en el bróker equivocado {: #wrong-broker }

Cuando haces clic en **Siguiente: Seleccionar archivos**, el asistente comprueba cada archivo que acabas de subir con el **Plugin de importación predeterminado** de su bróker. Si ese plugin no puede leer un archivo, probablemente el archivo pertenezca a otro bróker, y el asistente te pregunta al respecto antes de continuar (*Este archivo puede pertenecer a otro bróker*). De arriba abajo, muestra:

- **Asignado a** — el bróker en el que está el archivo, con su icono, y su plugin predeterminado, marcado como *no puede leerlo*;
- **Notas del plugin** — por qué ese plugin no puede leer el archivo, cuando lo indica: en tu idioma si existe una traducción;
- **Moverlo a** — el bróker cuyo plugin predeterminado *puede leerlo*. Cuando los plugins predeterminados de varios brókers lo leen, el aviso muestra esos brókers en su lugar: elige uno; el primero ya está seleccionado.

Después, elige:

- **Mover**, con el icono del bróker elegido en **Moverlo a** — el archivo se sube a ese bróker, en la misma sesión, y se elimina del incorrecto. Si el movimiento falla, un error lo indica y el archivo permanece donde estaba;
- **Mantenerlo aquí** — el archivo se queda, y el asistente lo lee con otro plugin que sí pueda, como antes: lo ves en la columna **Plugin** de **Seleccionar archivos**;
- **Eliminar** — el archivo se elimina.

Un aviso por archivo, por turno (*Archivo 1 de 3*); cerrarlo mantiene el archivo. Si eliminas todos los archivos que acabas de subir, el asistente se queda en **Subir**, listo para otros. Cuando ninguno de tus brókers tiene un plugin predeterminado que lea el archivo, el aviso nombra los plugins que sí lo leen — o indica que ninguno puede — y solo ofrece mantenerlo o eliminarlo.

Nunca se pregunta por los brókers sin un plugin de importación predeterminado, ni por los informes que reutilizas sin volver a subirlos.

<nav class="lf-step-nav" markdown>
[← Cómo importar transacciones](index.md){ .lf-step-nav__prev }
[Paso 2: Seleccionar archivos →](select-files.md){ .lf-step-nav__next }
</nav>
