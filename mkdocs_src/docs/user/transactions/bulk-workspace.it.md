# 🧰 Il workspace bulk {: #bulk-workspace }

Il workspace è una griglia di righe bozza, contrassegnate come **nuova**, **modifica** o **elimina**, in cui prepari le modifiche prima di scriverle. Nulla viene salvato finché non premi **Salva tutto**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="clone-flow" alt="Il workspace con una nuova riga, un trasferimento asset con le sue metà Da e A, sotto la barra degli strumenti con Cerca e aggiungi, Max Δ giorni, Importa e Aggiungi riga, e Verifica ora, valido e Salva tutto in fondo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## ✍️ Prepara e salva

1. Aggiungi righe con **Aggiungi riga** o **Importa**, inserisci quelle salvate con **Cerca e aggiungi**, oppure modifica le righe che hai aperto dall'elenco.
2. Risolvi i problemi elencati in alto sotto *Sono stati identificati degli errori nei campi*: un clic ti porta alla riga. Con molte righe, il controllo automatico si mette in pausa: premi **⚡ Verifica ora**.
3. Fai clic su **Salva tutto**: tutto viene scritto in una volta.

**Reimposta tutto** riporta ogni riga modificata a ciò che è salvato. **Annulla** chiude il workspace, chiedendo prima se hai modifiche non salvate.

### 🔍 Cerca e aggiungi {: #search-add }

**Cerca e aggiungi** apre le tue transazioni salvate, con i filtri dell'elenco, così puoi modificare più righe trovate in punti diversi con un unico **Salva tutto**. Una coppia viene inserita per intero: spunta una metà e la sua compagna segue.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="picker-modal" alt="La finestra Seleziona transazioni da aggiungere sopra il workspace: le transazioni salvate con le loro caselle di controllo e i filtri, e Aggiungi 0 in fondo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

## ✏️ Agisci su una riga

Ogni riga ha le proprie azioni:

- **Modifica riga** e **Clona riga**;
- **Segna per eliminazione**: una riga salvata viene eliminata al momento di **Salva tutto**, e **Ripristina** la recupera; una nuova riga esce semplicemente dal workspace;
- su una riga salvata, **Rimuovi dal batch** la toglie dal workspace, e **Reimposta riga** annulla le tue modifiche.

**Scollega coppia** su una riga collegata divide la coppia. Su una coppia salvata, la divisione attende **Salva tutto**: il workspace la conta (*1 split in coda*), e **Annulla** sulla riga la rimuove.

Una coppia è una sola riga nel workspace e viene eliminata per intero. Per eliminare solo un lato, dividi prima la coppia.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="bulk-delete-pair-modal" alt="Il workspace con una coppia di trasferimento asset come un'unica riga contrassegnata come elimina, le sue metà Da e A impilate in ciascuna cella, e l'avviso Per eliminare solo un lato, usa prima Dividi per scollegare la coppia" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

## ☑️ Agisci sulle righe spuntate

Spunta le righe per mostrare la barra di selezione in cima alla tabella; si sposta in fondo quando scorri. Offre **Reimposta selezionati**, **Collega le spese**, **Scollega le spese**, **Elimina selezionate** e, per una coppia corrispondente, **🔗 Promuovi coppia**, ciascuna con il numero di righe che coinvolge.

- Un'azione che non si applica alle righe spuntate non viene mostrata.
- Una che si applica ma è bloccata viene mostrata disattivata e spiega il motivo: **Promuovi coppia**, ad esempio, quando una delle due righe ha ancora commissioni collegate.

---

## 🔀 Unisci le due metà di un trasferimento

Quando due righe sembrano le due metà di un unico trasferimento o scambio, un banner verde propone di unirle con **Unisci**. Quando propone più di una coppia, **Unisci tutti (N)** le unisce in un colpo solo.

Il banner propone due metà distanti al massimo **Max Δ giorni**: il cursore sopra la griglia va da 0 a 14 giorni, inizialmente 3, e mantiene la tua scelta finché non chiudi la scheda del browser.

Quando le due righe hanno una descrizione diversa o tag diversi, una scelta si applica a ogni coppia:

- **Tutti sinistra**: la descrizione e i tag della prima riga, come li elenca il banner;
- **Tutti destra**: quelli della seconda riga;
- **Combina** (predefinito): entrambe le descrizioni e i tag di entrambe le righe.

!!! example "Combina"

    Il prelievo riporta *Risparmi mensili* con tag `pac`; il deposito riporta *Dalla banca* con tag `transfer`. Con **Combina** il trasferimento mantiene entrambe le descrizioni ed entrambi i tag.

Quando l'altra metà è già salvata ma non è nel workspace, il pulsante 💡, sopra la griglia e nel menu della riga, propone di aggiungerla. Una volta inserita, il banner propone la coppia.

??? info "Una descrizione combinata più lunga di 500 caratteri"

    Una descrizione può contenere al massimo 500 caratteri. Con **Combina**, una coppia le cui due descrizioni insieme superano tale limite non viene unita, e un messaggio indica quante coppie sono rimaste. Uniscile una per una con **Unisci**, dove puoi accorciare la descrizione.

??? info "Suggerimenti che non hai visualizzato"

    Se non hai mai aperto l'elenco 💡 o fatto clic sul banner verde, **Salva tutto** chiede prima: **Mostra i suggerimenti** li porta in vista, **Salva comunque** prosegue. Una volta che li hai visualizzati, non lo chiede più finché non chiudi il workspace.

---

## 🚦 Banner dopo un'importazione

Dopo un'importazione, i banner sopra la griglia elencano ciò che va controllato prima di **Salva tutto**:

| Banner | Cosa significa | Cosa fa **Salva tutto** |
|---|---|---|
| **Rosso** | Righe che l'importatore non ha compreso completamente | Rimane disabilitato finché non le completi |
| **Ambra** | Campi derivati automaticamente, da verificare | Chiede: **Rivedi** o **Salva comunque** |
| **Ambra, date** | Righe con data precedente al 1° gennaio 1900, di solito un errore di battitura. Elenca anche le righe scritte a mano | Chiede una volta sola per tutte le righe (*Sì, le date sono giuste*) |
| **Ambra, split** | Righe che potrebbero essere split azionari (Revolut e Trading212) | Collega un evento split a ciascuna, oppure crealo dal banner ([Revolut](import/revolut.md#stock-splits)) |

Fai clic su un banner per espandere il suo elenco, poi su una voce: la griglia passa alla pagina di quella riga e la evidenzia. Se i filtri delle colonne nascondono la riga, un messaggio te lo segnala.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="bulk-todo-banner" alt="Workspace bulk con il banner ambra dei campi da verificare espanso, una voce per riga con il relativo motivo, sopra le righe importate" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 📎 Commissioni collegate nel workspace {: #bulk-linked-charges }

Le commissioni di una transazione si trovano sotto di essa e vengono salvate con essa, nello stesso **Salva tutto**. Il collegamento, lo scollegamento e l'eliminazione funzionano come nell'elenco ([Nell'elenco e nel workspace](linked-charges/list.md)). Una modifica di tipo, broker o asset che interromperebbe un collegamento chiede prima conferma ([Quando una modifica interrompe un collegamento](linked-charges/changes.md)).

---

## ↩️ Dopo il salvataggio

Dopo un salvataggio, o dopo **Promuovi coppia** o **Scollega coppia**, la pagina Transazioni azzera la propria selezione, poiché quelle righe potrebbero essere cambiate; chiudendo o annullando la mantiene. Se l'azione **Promuovi coppia** o **Scollega coppia** viene rifiutata, nulla cambia: un messaggio di errore spiega il motivo e la conferma resta aperta.

---

## 🔗 Correlati

- 💸 **[Transazioni](index.md)** — l'elenco e le sue azioni
- 🔗 **[Collega o scollega una coppia](index.md#link-pairs)** — promuovi o dividi una coppia dall'elenco
- 📥 **[Come importare](import/how-to/index.md)** — la procedura guidata di importazione che riempie il workspace
