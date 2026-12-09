# 🧰 Il workspace bulk {: #bulk-workspace }

Il workspace bulk è una griglia di righe in bozza — contrassegnate come **nuova**, **modifica** o **eliminazione** — in cui prepari le modifiche prima di scriverle:

- **Aggiungi riga**, **Importa** e **Reimposta tutto** si trovano sopra la griglia. Selezionando le righe compare la barra della selezione in cima alla tabella — scende nella barra in basso quando scorri — con **Reimposta selezionate**, **Collega le spese**, **Scollega le spese**, **Elimina selezionate** e, per una coppia corrispondente, **🔗 Promuovi coppia**, ognuna col numero delle righe su cui agisce. Un'azione che non vale per le righe spuntate non compare; una che vale ma è bloccata compare spenta, e dice perché — **Promuovi coppia**, per esempio, quando una delle due ha ancora spese collegate.
- Le righe vengono controllate mentre lavori: i problemi compaiono in alto sotto *Sono stati trovati errori di validazione*, e un clic ti porta alla riga. Con molte righe, il controllo automatico si sospende — premi **⚡ Valida ora** prima di salvare.
- Quando due righe sembrano le due metà di un trasferimento o di un cambio, un banner verde propone di unirle con **Unisci** — due righe nuove, due righe già salvate, oppure una nuova e una già salvata. Quando propone più di una coppia, **Unisci tutto (N)** le unisce in un colpo solo. Se le due righe di una coppia hanno una descrizione diversa o tag diversi, una sola scelta vale per tutte le coppie: **Tutto a sinistra** mantiene la descrizione e i tag della prima riga, come mostrati nel banner; **Tutto a destra**, quelli della seconda riga; **Combina**, l'impostazione predefinita, mantiene entrambe le descrizioni e i tag di entrambe le righe. Una descrizione può contenere al massimo 500 caratteri, come in qualsiasi transazione: con **Combina**, una coppia le cui due descrizioni insieme supererebbero quel limite non viene unita, e un messaggio dice quante coppie sono state lasciate — uniscile una alla volta con **Unisci**, dove puoi accorciare la descrizione.
- Quando l'altra metà è già salvata ma non è nel workspace bulk — un trasferimento il cui primo lato hai importato il mese scorso, per esempio — il pulsante 💡, sopra la griglia e nel menu della riga, propone di aggiungerla: una volta dentro, il banner propone la coppia.
- **Salva tutto** scrive tutto in una volta. Se ci sono suggerimenti di unione che non hai esaminato — il 💡 non è mai stato aperto, il banner verde non è mai stato cliccato — chiede prima (*Suggerimenti che non hai ancora esaminato*): **Mostra i suggerimenti** apre l'elenco del 💡, oppure porta in vista il banner; **Salva comunque** prosegue. Dopo che hai esaminato, non chiede più finché non chiudi il workspace bulk. **Annulla** chiude il workspace bulk, chiedendo prima se hai modifiche non salvate.

??? warning "🚦 Banner dopo un'importazione — quando compaiono"

    Dopo un'importazione, i banner sopra la griglia elencano cosa controllare prima di **Salva tutto**:

    - **rosso** — righe che l'importatore non ha compreso del tutto: **Salva tutto** resta disabilitato finché non le completi;
    - **ambra** — campi derivati automaticamente da verificare: **Salva tutto** ti chiede prima di **Esaminarli** oppure di premere **Salva comunque**;
    - **ambra, date** — righe datate prima del 1° gennaio 1900, elencate una per una (clicca una voce per andare alla riga corrispondente): **Salva tutto** chiede una volta sola per tutte (*Sì, le date sono corrette*). Una data così antica di solito è un errore di battitura; una volta confermata viene salvata come qualsiasi altra.
    - **ambra** — righe che potrebbero essere split (importazioni Revolut e Trading212): collega a ciascuna un evento split, oppure crealo dal banner; vedi [Revolut](import/revolut.md#stock-splits).

    Clicca un banner per espanderne l'elenco, poi una voce: la griglia passa alla pagina di quella riga e la evidenzia. I problemi di bilanciamento elencano le righe che li causano (*Righe del workspace: …*), e un clic apre la prima nell'ordine corrente. Se i filtri delle tue colonne nascondono la riga, un messaggio te lo segnala.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="bulk-todo-banner" alt="Workspace bulk con il banner dei campi da verificare espanso e la riga della voce cliccata evidenziata nella griglia">
</div>

Dopo un salvataggio, oppure dopo un'operazione **Promuovi coppia** o **Dividi coppia**, la pagina Transazioni azzera la sua selezione, poiché quelle righe potrebbero essere cambiate; chiudere o annullare la mantiene. Se un'operazione **Promuovi coppia** o **Dividi coppia** viene rifiutata, nulla cambia: un messaggio di errore spiega perché, e la conferma resta aperta.
