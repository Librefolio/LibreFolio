# 🧩 Diagnostica plugin

Il pannello comprimibile **Diagnostica plugin** riporta lo stato dei registri dei plugin — **Asset**
(provider di prezzi), **Arricchitori**, **FX** (provider di tassi di cambio), **BRIM** (importatori da broker), **Segnali**
(indicatori) e **Rischio** (analisi del rischio) — e, sotto di essi, degli **Strumenti**.

Ogni registro è contrassegnato come **Tutti caricati** (verde) oppure elenca i **plugin che non è stato possibile importare** (rosso), con il nome del file e l'errore originale. Se nel resto dell'applicazione non compare un provider, un arricchitore, un importatore, un indicatore o un'analisi del rischio che ti aspettavi, questo pannello ti dice perché: un plugin che non si carica all'avvio semplicemente non viene registrato.
<div class="screenshot-container" style="max-width: 620px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="about-plugin-diagnostics" alt="Pannello comprimibile Diagnostica plugin nella scheda Informazioni">
</div>

---

## 🧰 Strumenti e diagnostica degli strumenti {: #tool-diagnostics }

Sotto i registri, il pannello **Strumenti** elenca il catalogo degli [Strumenti](../../tools/index.md). È
di sola lettura — non viene eseguito alcun calcolo, test o riparazione — e si carica solo quando apri
**Diagnostica plugin**; **Ricarica** lo rilegge. Per ogni strumento vedi il nome e la descrizione,
un link **Documentazione**, il suo codice e `Version: <contract_version>`, e se un'interfaccia
compatibile è inclusa nel frontend che stai usando. La versione dell'implementazione non è mostrata
qui, e la coppia di versioni `Backend/API · UI` compare solo sulle schede della pagina Strumenti e
nell'intestazione di uno strumento aperto.

Apri **Diagnostica strumenti** per caricare un'istantanea del processo server che ha risposto:

- l'**Ambito dell'istantanea** e l'**identificatore del processo API**;
- l'**Istantanea del pool di esecuzione**: se il pool è disponibile, i job attivi, in coda, in attesa,
  completati e falliti, e le corsie degradate;
- gli **Strumenti caricati in questo processo API**, ciascuno con nome, codice e versione del contratto, e
  gli eventuali **Errori di rilevamento**;
- i **Limiti effettivi della piattaforma**, in un pannello comprimibile a parte.

L'istantanea descrive un singolo processo server, non l'intera istanza, e non si aggiorna da sola:
ricaricala per rileggerla.

<div class="screenshot-container" style="max-width: 620px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="about-tool-diagnostics" alt="Pannello Strumenti in Diagnostica plugin, con l'allocatore PAC e Diagnostica strumenti aperti">
</div>
