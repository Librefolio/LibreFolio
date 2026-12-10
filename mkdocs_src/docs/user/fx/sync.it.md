# 🔄 Sincronizzazione FX

Le coppie con un provider ottengono i propri tassi da fonti ufficiali delle banche centrali. LibreFolio li scarica
quando aggiungi una coppia, ogni volta che fai richiesta e — se il tuo amministratore l'ha attivata — secondo una
pianificazione.

---

## 🔄 Sincronizza tutte le coppie

1. Nella [pagina FX](index.md), scegli il periodo nel selettore di date. Scegli **Tutto** per l'intera
   cronologia.
2. Clicca **Sincronizza tutto**. La finestra **Sincronizza tassi FX** elenca ogni coppia con un provider: le coppie
   con soli tassi manuali non hanno nulla da scaricare.
3. Clicca **Avvia sincronizzazione**.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="sync-progress" alt="Avanzamento sincronizzazione" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 📊 Leggere i risultati

- Ogni riga mostra una coppia, il provider che ha risposto, **↓** i tassi scaricati e **Δ** i tassi
  nuovi o modificati.
- Una riga ambra significa che il provider non ha inviato tassi per il periodo; una riga rossa significa che
  la sincronizzazione non è riuscita. Passa il mouse sul messaggio per leggerlo per intero e clicca il pulsante ↻
  della riga per riprovare quella coppia.
- Il riepilogo in basso mostra quante coppie sono state sincronizzate e i totali. **Riprova N fallite** esegue
  di nuovo tutte le coppie non riuscite.
- Una cronologia lunga può richiedere più tempo: se la finestra segnala *Richiesta scaduta*, aumenta il suo
  **Timeout**, poi clicca **Riprova N fallite**.

---

## 🎯 Sincronizza una coppia

- Nella pagina FX, il pulsante **Sincronizza** della scheda di una coppia, o di una riga della tabella, scarica i tassi
  di quella coppia per il periodo selezionato. Un messaggio riporta il risultato.
- Nella [pagina di dettaglio](detail/index.md) della coppia, **Sincronizza** apre la finestra di sincronizzazione per la coppia e per
  qualsiasi coppia o asset con cui la confronti sul grafico.

**Sincronizza** è disattivato per le coppie con soli tassi manuali.

---

## ⏳ Una sincronizzazione per coppia alla volta

Una coppia viene sincronizzata da una richiesta alla volta. Mentre una coppia è in fase di sincronizzazione, sono disattivati tutti i pulsanti **Sincronizza** relativi alla coppia — sulla scheda della coppia, nella riga della tabella e nella pagina della coppia — e il pulsante **Avvia** nella finestra di sincronizzazione quando questa comprende la coppia; mostrano il messaggio **Una sincronizzazione di EUR/USD è già in corso: attendi che finisca.** Nulla viene messo in coda: al termine della sincronizzazione, i pulsanti tornano disponibili e puoi avviare la successiva. **Sincronizza tutto** vale come una sincronizzazione di ogni coppia che comprende, quindi una sincronizzazione più breve relativa a una singola coppia non può essere avviata mentre questa è in corso.

Lo stesso vale tra schede del browser e utenti: il server rifiuta una seconda sincronizzazione di una coppia in fase di sincronizzazione, e l'app lo dice con le stesse parole. La sincronizzazione automatica (viene eseguita nei giorni e negli orari impostati dall'amministratore) lascia alla tua sincronizzazione la coppia che stai sincronizzando e prende le altre.

## ⚠️ Cosa cambia una sincronizzazione

- Le date del periodo già memorizzate assumono il valore del provider; le date mancanti vengono aggiunte.
  Prima di iniziare, la finestra avvisa se il periodo contiene già tassi memorizzati e, in tal caso, indica per quante delle coppie incluse.
- Le date al di fuori del periodo vengono lasciate invariate.
- Se la prima rotta di una coppia fallisce, LibreFolio prova la successiva: vedi
  [Configurazione provider](detail/provider.md).

!!! warning "Il provider ha l'ultima parola"

    Una sincronizzazione sovrascrive i tassi che hai modificato manualmente all'interno del suo periodo. Per conservare i tuoi tassi, usa una
    coppia senza provider (solo tassi manuali).

??? tip "🕰️ Cronologia più vecchia mancante — quando il grafico di una coppia inizia più tardi del previsto"

    Una coppia che aggiungi con un provider scarica da sola l'intera cronologia. Se il grafico di una coppia più vecchia
    inizia più tardi della cronologia del provider, imposta il periodo nella pagina FX su **Tutto** e clicca
    **Sincronizza tutto** una volta: LibreFolio scarica tutto ciò che i provider pubblicano, fino a oggi.

---

## 🕐 Sincronizzazione automatica

Quando il tuo amministratore attiva lo scheduler in background, LibreFolio aggiorna da solo i tassi recenti di
ogni coppia con un provider, agli orari scelti: vedi
[Scheduler dati di mercato](../../admin/settings/scheduler.md#market-data-scheduler).

---

## 🔗 Correlati

- ➕ **[Aggiungere una coppia](add-pair.md)** — Rotte dirette e a catena
- 🔌 **[Provider FX](providers/index.md)** — Le banche centrali da cui LibreFolio legge i tassi
- ⚙️ **[Configurazione provider](detail/provider.md)** — Rotte, priorità e fallback di una coppia
- 🧑‍💻 Per gli sviluppatori: **[Configurazione e routing FX](../../developer/backend/fx/configuration/index.md)**
