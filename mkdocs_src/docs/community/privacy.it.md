# 🔒 Privacy di questa guida

Questa pagina riguarda la guida che stai leggendo: il sito pubblico e la copia presente in un'installazione di LibreFolio sotto
`/mkdocs/`. L'app conserva i propri dati e apre le proprie connessioni, che questa pagina non tratta.

Chi gestisce un'installazione può leggere tutto ciò che contiene. Puoi prendere una copia dei tuoi dati con
**Scarica i miei dati**, nel tuo [profilo](../user/settings/profile/index.md#your-data). Se gestisci
un'installazione, leggi [Privacy per chi ospita](../admin/privacy_for_hosts.md).

La guida non ha strumenti di analisi e non imposta cookie. La ricerca viene eseguita nel tuo browser.

---

## 💾 Cosa la guida conserva nel tuo browser

| Nome | Cosa ricorda |
|---|---|
| `….__palette` | Il tema chiaro o scuro |
| `gallery-lang` | La lingua degli screenshot |
| `librefolio-locale`, `librefolio-theme` | La tua lingua e il tuo tema, condivisi con l'app |
| `lf-docs-search-all-languages` | Se la ricerca cerca in tutte le lingue |
| `….__source` | I dati di GitHub in cima alla pagina |
| `lf-docs-search-query`, `docs-scroll-pct` | La tua ricerca e la tua posizione nella pagina, mentre si ricarica |

`…` sta per l'indirizzo della guida, ad esempio `/mkdocs/`.

Le ultime due righe vengono dimenticate quando chiudi la scheda; le altre restano finché non cancelli i dati del sito.

All'interno di un'installazione, la guida e l'app condividono lo stesso indirizzo, quindi la guida legge il tema e la lingua dell'app.

---

## 🌐 Altri siti contattati dal tuo browser

Ciascuno di questi siti può vedere il tuo indirizzo IP, il tuo browser e l'indirizzo del sito che ospita la guida.

| Sito | Quando | A cosa serve |
|---|---|---|
| GitHub (`api.github.com`) | In qualsiasi pagina | Stelle, fork e ultima versione in cima |
| GitHub (`raw.githubusercontent.com`, `api.github.com`) | Nella pagina iniziale, vicino ai numeri dei download | Statistiche dei download |
| Una banca centrale, un broker o un servizio di quotazioni | Quando la guida non ha una copia del suo logo (pochi siti), o quando non si carica né la copia della guida né quella della guida pubblica | Quel logo |

La guida mostra le proprie copie dei loghi di banche, broker e servizi di quotazioni, quindi leggere di uno di essi non
contatta il suo sito. Fanno eccezione i pochi siti che non permettono alla guida di conservarne una copia.

Un sito che invia un file al tuo browser può anche impostare i propri cookie.

Un link a un altro sito contatta quel sito solo quando ci fai clic.

### 🏠 Una copia dentro un'installazione

È il tuo server a inviare queste pagine, e chi lo gestisce decide cosa registra nei log. Il browser contatta anche:

- **La guida pubblica** (`librefolio.github.io`), in ogni pagina, per l'elenco delle pagine di ciascuna lingua.
- **La guida pubblica** di nuovo per gli screenshot e i loghi che la copia non contiene, come gli screenshot nell'immagine
  Docker leggera.
- **jsDelivr** per formule e diagrammi, solo se i file della guida destinati a questo non si caricano.

---

## 🌍 Il sito pubblico

La guida pubblica è ospitata su GitHub Pages. GitHub registra e conserva l'indirizzo IP di ogni visitatore per motivi di
sicurezza, che il visitatore abbia effettuato l'accesso a GitHub oppure no
([la descrizione di GitHub](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages#data-collection)).

Il modo in cui GitHub tratta questi dati è descritto nella
[Dichiarazione sulla privacy di GitHub](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement).
