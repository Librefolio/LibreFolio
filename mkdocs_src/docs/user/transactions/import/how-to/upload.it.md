# 📤 Passaggio 1: Carica

Trascina i tuoi report nella procedura guidata, oppure fai clic per sceglierli (CSV, XLSX o XLS), e assegna ciascuno al suo broker — o tutti in una volta con **Assegna broker per i caricamenti**. Un broker mancante può essere creato dallo stesso elenco (**Crea nuovo**).

- Ogni report che carichi viene conservato: per riutilizzarne uno, salta questo passaggio con **Avanti: Seleziona file**.
- Per togliere dei file dall'elenco prima di caricarli, selezionali: la barra sopra la tabella mostra **Rimuovi** con il numero di file che toglie.
- Quando un conto arriva in più esportazioni (ad es. [Danske Bank](../danske-bank/index.md)), caricale insieme: se ne manca una, la procedura guidata resta qui e la nomina.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-step1" alt="Procedura guidata, passaggio 1: Carica" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

## 🧭 Un file nel broker sbagliato {: #wrong-broker }

Quando fai clic su **Avanti: Seleziona file**, la procedura guidata controlla ogni file appena caricato rispetto al **Plugin di importazione predefinito** del suo broker. Se quel plugin non riesce a leggere un file, probabilmente il file appartiene a un altro broker, e la procedura guidata te lo chiede prima di proseguire (*Questo file potrebbe appartenere a un altro broker*). Dall'alto verso il basso, mostra:

- **Assegnato a** — il broker in cui si trova il file, con la sua icona, e il suo plugin predefinito, contrassegnato come *non riesce a leggerlo*;
- **Note dal plugin** — perché quel plugin non riesce a leggere il file, quando ne indica il motivo: nella tua lingua quando esiste una traduzione;
- **Spostalo in** — il broker il cui plugin predefinito *riesce a leggerlo*. Quando i plugin predefiniti di più broker riescono a leggerlo, il messaggio elenca invece quei broker: scegline uno, il primo è già selezionato.

Poi scegli:

- **Sposta**, con l'icona del broker scelto in **Spostalo in** — il file viene caricato su quel broker, nella stessa sessione, e rimosso da quello sbagliato. Se lo spostamento non riesce, un errore lo segnala e il file resta dov'era;
- **Mantienilo qui** — il file resta, e la procedura guidata lo legge con un altro plugin che può farlo, come prima: lo vedi nella colonna **Plugin** di **Seleziona file**;
- **Rimuovi** — il file viene eliminato.

Un messaggio per file, uno alla volta (*File 1 di 3*); chiudendolo il file viene mantenuto. Se rimuovi tutti i file appena caricati, la procedura guidata resta su **Carica**, pronta per altri. Quando nessuno dei tuoi broker ha un plugin predefinito che legga il file, il messaggio indica i plugin che lo leggono — o dice che nessuno può farlo — e offre solo di mantenerlo o rimuoverlo.

I broker senza un plugin di importazione predefinito non vengono mai interrogati, e nemmeno i report che riutilizzi senza caricarli di nuovo.

<nav class="lf-step-nav" markdown>
[← Come importare le transazioni](index.md){ .lf-step-nav__prev }
[Passaggio 2: Seleziona file →](select-files.md){ .lf-step-nav__next }
</nav>
