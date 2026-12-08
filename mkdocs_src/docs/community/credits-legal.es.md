# ⚖️ Créditos y aspectos legales

## 🏆 Créditos

LibreFolio es un proyecto hecho con cariño, creado para empoderar a las personas con soberanía sobre sus datos financieros.

### 👥 Equipo principal

* **Emanuele Alfano** - *Creador y desarrollador principal*
    * Concepto, arquitectura, backend (FastAPI), frontend (SvelteKit) y DevOps.
* **Nicoleta Alfano** - *Arte y diseño*
    * Diseño del logotipo, paleta de colores e identidad visual.

### 🤖 Desarrollo asistido por IA

Este proyecto se desarrolló con el apoyo de asistentes avanzados de programación con IA, utilizando una metodología estructurada **Planificar -> Desarrollar -> Probar -> Revisar**.

* **Metodología**: Cada funcionalidad comienza con un plan detallado por escrito, seguido de desarrollo iterativo, pruebas rigurosas y revisión.
* **Transparencia**: El mantenedor conserva los planes y su historial en un repositorio local e independiente del diario del desarrollador (`LibreFolio_developer_journal`). No forma parte de
  este repositorio público.

### 🌐 Traducciones de la documentación

La documentación multilingüe (italiano, francés, español) se generó automáticamente usando [**Aphra**](https://github.com/DavidLMS/aphra) — un flujo de trabajo de traducción agéntico basado en LLM, de código abierto, creado por David LMS. El pipeline de traducción integra el flujo de trabajo de Aphra (Analizar → Traducir → Criticar → Refinar) con un sistema personalizado de diferencias estructurales para garantizar la calidad.

---

## 📜 Legal y licencia

LibreFolio es software de código abierto con licencia **GNU Affero General Public License v3.0 (AGPL-3.0)**.

### 📋 Qué significa esto para ti

* ✅ **Usar**: Eres libre de usar este software con fines privados o comerciales.
* ✅ **Modificar**: Puedes modificar el código fuente para adaptarlo a tus necesidades.
* ✅ **Distribuir**: Puedes compartir copias del software.
* 🔄 **Compartir igual**: Si modificas el software y lo pones a disposición de otros (incluso a través de una red), **debes** publicar tus modificaciones bajo la misma licencia AGPL-3.0.

### 📄 Texto completo de la licencia

El texto completo de la licencia está disponible en el archivo [LICENSE](https://github.com/Librefolio/LibreFolio/blob/main/LICENSE) del repositorio.

```text
GNU AFFERO GENERAL PUBLIC LICENSE
Version 3, 19 November 2007

Copyright (C) 2007 Free Software Foundation, Inc. <https://fsf.org/>
Everyone is permitted to copy and distribute verbatim copies
of this license document, but changing it is not allowed.
...
(See repository for full text)
```

---

## 🧩 Código abierto de terceros

LibreFolio se apoya en la comunidad de código abierto. Sus capacidades
cuantitativas, en particular, son posibles gracias a:

| Biblioteca | Licencia | Se usa para |
|---------|---------|----------|
| [QuantLib](https://www.quantlib.org/) | BSD 3-Clause | Motor de simulación (análisis de riesgos) |
| [Riskfolio-Lib](https://github.com/dcajasn/Riskfolio-Lib) | BSD 3-Clause | Optimización de carteras y contribución al riesgo |
| [TA-Lib](https://github.com/TA-Lib/ta-lib) | BSD | Rutinas nativas de análisis técnico |
| [pandas-ta-classic](https://github.com/xgboosted/pandas-ta-classic) | MIT | Indicadores técnicos |
| [NumPy](https://numpy.org/) · [SciPy](https://scipy.org/) · [pandas](https://pandas.pydata.org/) | BSD 3-Clause | Fundamentos numéricos y de datos |

Todas ellas tienen licencias permisivas y son totalmente compatibles con la licencia AGPL-3.0
de LibreFolio. Sus avisos de copyright se reproducen —tal como exigen sus licencias para la
redistribución binaria, como ocurre con nuestra imagen de Docker— en
[**THIRD_PARTY_LICENSES.md**](https://github.com/Librefolio/LibreFolio/blob/main/THIRD_PARTY_LICENSES.md),
que también incluye la lista completa de atribuciones y la cita solicitada por el
autor de Riskfolio-Lib.
