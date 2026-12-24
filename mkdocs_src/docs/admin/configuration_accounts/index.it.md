# 👥 Configurazione: Account e ricerca degli asset

Chi può **registrarsi** sul tuo LibreFolio, quanti account può ospitare, il limite sugli accessi falliti,
l'**amministratore iniziale** e l'accesso con **il tuo provider**; poi le opzioni della ricerca degli asset: quali provider sono attivi, il loro ordine nei
risultati e la ricerca web opzionale.

- **Dove scriverlo**: nel file `.env` di LibreFolio ([Configurazione](../configuration/index.md), la prima pagina della guida,
  spiega il file e le sue altre opzioni). Poi riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`.
- **Dall'interno dell'app**: le scelte corrispondenti sono in [Impostazioni globali](../settings/index.md)
  (**Impostazioni › Amministrazione**). Una variabile impostata ha la precedenza: ogni pagina spiega come.

| Pagina | Cosa imposta |
| --- | --- |
| 👥 [Account e registrazioni](sign_ups.md) | Chi può registrarsi, il limite di account, i valori predefiniti di un nuovo account, l'indirizzo usato nei link |
| 📏 [Quando l'istanza è piena](user_limit.md) | Cosa succede al limite di account, e quando gli account attivi lo superano |
| 🚦 [Accessi falliti](login_limit.md) | Il limite che blocca i tentativi di indovinare la password, il suo comportamento dietro un proxy e la possibilità di disattivarlo |
| 👑 [L'amministratore iniziale](initial_admin.md) | Un amministratore creato al primo avvio, con un link di configurazione |
| 🪪 [Accesso con il tuo provider (SSO)](sso.md) | Il pulsante che fa entrare con il tuo server di accesso, le sue variabili, cosa controllare quando non funziona |
| 🧩 [SSO: esempi per provider](sso_examples.md) | Authelia, Authentik, Keycloak, Rauthy e Pocket ID, passo per passo |
| 👥 [SSO: chi entra dal provider](sso_people.md) | Account nuovi, indirizzi email, persone che se ne vanno, un altro provider |
| 🔑 [Riservare o spegnere la password](password_login.md) | Chi può ancora usare una password accanto al provider, e come rientrare |
| 🔌 [Ordine di ricerca e provider attivi](providers.md) | Quali provider un'istanza mantiene, e quali vengono prima nella ricerca |
| 🔎 [Ricerca web per nuovi asset](web_search.md) | La ricerca web che trova la pagina di un asset quando nessun provider riesce a trovarla |

---

## 🔗 Correlati {: #related }

- 📄 **[Configurazione](../configuration/index.md)** — Creazione del file `.env`, opzioni principali, parametri impostati dagli strumenti, …
- 📄 **[Configurazione: segreti e impostazioni dei plugin](../configuration_secrets/index.md)** — Segreti, impostazioni dei plugin
- 📄 **[Configurazione: controlli e protezioni](../configuration_security/index.md)** — Controlli all'avvio, protezioni del browser, arresto del server
