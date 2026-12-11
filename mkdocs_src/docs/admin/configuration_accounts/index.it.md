# 👥 Configurazione: Account e ricerca degli asset

Chi può **registrarsi** sul tuo LibreFolio, quanti account può contenere, il limite sugli accessi falliti e
l'**amministratore iniziale**; poi due opzioni della ricerca degli asset: l'ordine dei provider di prezzi nei
risultati e la ricerca web opzionale.

- **Dove scriverlo**: nel file `.env` di LibreFolio ([Configurazione](../configuration/index.md), la prima pagina della guida,
  spiega il file e le sue altre opzioni). Poi riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`.
- **Dall'interno dell'app**: le scelte corrispondenti sono in [Impostazioni globali](../settings/index.md)
  (**Impostazioni › Amministrazione**). Una variabile impostata ha la precedenza: ogni pagina spiega come.

---

## 🔗 Correlati {: #related }

- 📄 **[Configurazione](../configuration/index.md)** — Creazione del file `.env`, opzioni principali, parametri impostati dagli strumenti, …
- 📄 **[Configurazione: segreti e impostazioni dei plugin](../configuration_secrets/index.md)** — Segreti, impostazioni dei plugin
- 📄 **[Configurazione: controlli e protezioni](../configuration_security/index.md)** — Controlli all'avvio, protezioni del browser, arresto del server
