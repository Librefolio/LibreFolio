# 🧩 Diagnostica plugin

Un plugin che non si carica all'avvio non viene registrato e semplicemente manca nel resto dell'applicazione. Il
pannello comprimibile **Diagnostica plugin** della scheda [Informazioni](index.md) ti dice perché.

<div class="screenshot-container" style="max-width: 620px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="about-plugin-diagnostics" alt="Pannello comprimibile Diagnostica plugin nella scheda Informazioni">
</div>

Riporta lo stato di ogni registro dei plugin: **Asset** (provider di prezzi), **Arricchitori**, **FX** (provider di tassi
di cambio), **BRIM** (importatori da broker), **Segnali** (indicatori) e **Rischio** (analisi del rischio), poi gli
**Strumenti**. Ogni registro è contrassegnato come **Tutti caricati** (verde) oppure elenca i **plugin che non è stato
possibile importare** (rosso), con il nome del file e l'errore.

---

## 🧰 Strumenti e diagnostica degli strumenti {: #tool-diagnostics }

Sotto i registri, il pannello **Strumenti** elenca il catalogo degli [Strumenti](../../tools/index.md). È di sola
lettura: non esegue alcun calcolo, test o riparazione. Si carica quando apri **Diagnostica plugin**; **Ricarica** lo
rilegge.

Per ogni strumento: il nome e la descrizione, un link **Documentazione**, il suo codice e `Version: <contract_version>`,
e se il frontend che stai usando include un'interfaccia compatibile. La coppia di versioni `Backend/API · UI` non è
qui: compare sulle schede della pagina Strumenti e nell'intestazione di uno strumento aperto.

Apri **Diagnostica strumenti** per caricare un'istantanea del processo server che ha risposto:

- l'**Ambito dell'istantanea** e l'**identificatore del processo API**;
- l'**Istantanea del pool di esecuzione**: se il pool è disponibile, i job attivi, in coda, in attesa,
  completati e falliti, e le corsie degradate;
- gli **Strumenti caricati in questo processo API**, ciascuno con nome, codice e versione del contratto e, in un riquadro richiudibile **Operazioni**, ogni operazione: se è deterministica, il tempo massimo del motore e la memoria massima, nelle unità dei limiti della piattaforma; e
  gli eventuali **Errori di rilevamento**;
- i **Limiti effettivi della piattaforma**, in un pannello comprimibile a parte.

L'istantanea descrive un singolo processo server, non l'intera istanza, e non si aggiorna da sola:
ricaricala per rileggerla.

<div class="screenshot-container" style="max-width: 620px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="about-tool-diagnostics" alt="Pannello Strumenti in Diagnostica plugin, con l'allocatore PAC e Diagnostica strumenti aperti">
</div>

---

## 🔗 Voci correlate

- ℹ️ **[Informazioni](index.md)** — Versione, licenza e informazioni di sistema
- 🧰 **[Strumenti](../../tools/index.md)** — Gli strumenti stessi
