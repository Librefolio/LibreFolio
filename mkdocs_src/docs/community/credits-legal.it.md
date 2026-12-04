# ⚖️ Crediti e note legali

## 🏆 Crediti

LibreFolio è un progetto nato dalla passione, creato per dare alle persone la sovranità sui propri dati finanziari.

### 👥 Team principale

* **Emanuele Alfano** - *Ideatore e sviluppatore principale*
    * Ideazione, Architettura, Backend (FastAPI), Frontend (SvelteKit) e DevOps.
* **Nicoleta Alfano** - *Grafica e design*
    * Design del logo, palette colori e identità visiva.

### 🤖 Sviluppo assistito dall'IA

Questo progetto è stato sviluppato con il supporto di assistenti avanzati di programmazione basati sull’IA, utilizzando una metodologia strutturata **Pianificazione -> Sviluppo -> Test -> Revisione**.

* **Metodologia**: Ogni funzionalità inizia con un piano dettagliato scritto, seguito da sviluppo iterativo, test rigorosi e revisione.
* **Trasparenza**: I piani e la loro cronologia sono conservati dal manutentore in un repository locale separato dedicato al diario dello sviluppatore (`LibreFolio_developer_journal`). Non fa parte di questo repository pubblico.

### 🌐 Traduzioni della documentazione

La documentazione multilingue (italiano, francese, spagnolo) è stata generata automaticamente usando [**Aphra**](https://github.com/DavidLMS/aphra) — un flusso di lavoro open-source per la traduzione agentica basato su LLM, realizzato da David LMS. La pipeline di traduzione integra il flusso di lavoro Analizza → Traduci → Critica → Perfeziona di Aphra con un sistema personalizzato di diff strutturale per garantire la qualità.

---

## 📜 Note legali e licenza

LibreFolio è un software open-source distribuito con licenza **GNU Affero General Public License v3.0 (AGPL-3.0)**.

### 📋 Cosa significa per te

* ✅ **Uso**: Sei libero di utilizzare questo software per scopi privati o commerciali.
* ✅ **Modifica**: Puoi modificare il codice sorgente per adattarlo alle tue esigenze.
* ✅ **Distribuzione**: Puoi condividere copie del software.
* 🔄 **Condividi allo stesso modo**: Se modifichi il software e lo rendi disponibile ad altri (anche tramite una rete), **devi** rilasciare le tue modifiche con la stessa licenza AGPL-3.0.

### 📄 Testo completo della licenza

Il testo completo della licenza è disponibile nel file [LICENSE](https://github.com/Librefolio/LibreFolio/blob/main/LICENSE) del repository.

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

## 🧩 Open-source di terze parti

LibreFolio poggia sulle spalle della comunità open-source. Le sue capacità quantitative, in particolare, sono rese possibili da:

| Libreria | Licenza | Utilizzata per |
|---------|---------|----------|
| [QuantLib](https://www.quantlib.org/) | BSD 3-Clause | Motore di simulazione (Analisi del rischio) |
| [Riskfolio-Lib](https://github.com/dcajasn/Riskfolio-Lib) | BSD 3-Clause | Ottimizzazione del portafoglio e contributo al rischio |
| [TA-Lib](https://github.com/TA-Lib/ta-lib) | BSD | Routine native di analisi tecnica |
| [pandas-ta-classic](https://github.com/xgboosted/pandas-ta-classic) | MIT | Indicatori tecnici |
| [NumPy](https://numpy.org/) · [SciPy](https://scipy.org/) · [pandas](https://pandas.pydata.org/) | BSD 3-Clause | Fondamenti numerici e di dati |

Tutte queste librerie hanno licenze permissive e sono pienamente compatibili con la licenza AGPL-3.0 di LibreFolio. I loro avvisi di copyright sono riprodotti — come richiesto dalle rispettive licenze per la ridistribuzione binaria, come nel caso della nostra immagine Docker — in [**THIRD_PARTY_LICENSES.md**](https://github.com/Librefolio/LibreFolio/blob/main/THIRD_PARTY_LICENSES.md), che contiene anche l'elenco completo delle attribuzioni e la citazione richiesta dall'autore di Riskfolio-Lib.
