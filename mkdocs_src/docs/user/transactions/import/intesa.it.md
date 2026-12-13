# 📥 <img src="https://www.intesasanpaolo.com/favicon.ico" alt=""> Intesa Sanpaolo

!!! warning "Alpha — costruito con un utente, in via di rifinitura"

    Questo plugin è una **prima versione**, costruita sulle esportazioni reali di un utente — l'elenco movimenti e
    l'istantanea del portafoglio — che ci aiuta a rifinirla. Controlla ogni riga importata; ogni segnalazione ci aiuta a migliorarla.

LibreFolio legge due esportazioni di Intesa Sanpaolo, in **CSV** o **Excel (XLSX)**, così come le scarichi:

- l'**elenco movimenti** — le cedole, i dividendi, le commissioni e le imposte di un periodo;
- l'**istantanea del portafoglio** (*patrimonio*) — le tue posizioni al loro costo fiscale, e il tuo saldo di cassa.

## 🧭 Quali file devo importare?

=== "Account appena creato"

    Importa l'**elenco movimenti**: fornisce le cedole, i dividendi, le commissioni e le imposte. LibreFolio
    non ne ricava acquisti o vendite, quindi aggiungi i tuoi acquisti manualmente con il
    [modulo transazione](../form.md), o con un file [CSV generico](generic-csv.md).

=== "Account con storico (consigliato)"

    Intesa esporta circa **un anno** di movimenti, e LibreFolio non ne ricava acquisti o vendite.
    Inizia invece dall'istantanea del portafoglio:

    1. Importa l'**istantanea del portafoglio**. Aggiunge un **Deposito** per il tuo saldo di cassa e una
       **Rettifica** per ogni posizione, al suo costo fiscale, tutte datate alla data dell'istantanea: la data
       di quotazione più recente nel report.
    2. Imposta la **Data apertura conto** del broker a quel giorno. I movimenti più vecchi sono già conteggiati
       nell'istantanea: la procedura guidata li contrassegna come **Prima dell'apertura** e li esclude
       ([come funziona](how-to/review.md#opening-date)).
    3. Da quel momento in poi, importa l'**elenco movimenti** per le nuove cedole, i dividendi, le commissioni e le imposte.

## 📥 Come esportare

### 🔍 Passaggio 1 — Apri la ricerca avanzata

Nella pagina iniziale della tua banca online, clicca su **RICERCA AVANZATA**, accanto a **Ultime Operazioni**.

![Intesa Sanpaolo — pagina iniziale, RICERCA AVANZATA accanto a Ultime Operazioni](../../../static/broker-guides/IntesaSanPaolo/01_ISP_RicercaAvanzata.jpg){ style="max-height: 460px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

### 🗓️ Passaggio 2 — Filtra e scarica i movimenti

Imposta **Tipologia Operazione** su **Operazioni titoli**, scegli il periodo in **Da** e **A**, clicca su **APPLICA**, poi su **SCARICA EXCEL**.

![Intesa Sanpaolo — Tipologia Operazione impostata su Operazioni titoli, periodo, APPLICA e SCARICA EXCEL](../../../static/broker-guides/IntesaSanPaolo/02_ISP_FiltraExport.png){ style="max-height: 460px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

### 📊 Passaggio 3 — Scarica l'istantanea del portafoglio

Per un account con storico, apri **Patrimonio** dalla pagina iniziale e scarica le posizioni del
tuo *Deposito Amministrato*.

## 🔄 Cosa viene importato

| Nell'elenco movimenti (**Operazione**) | Importato come |
|:---------------------------------------|:------------|
| *Cedole* | **Interesse**, collegato al titolo indicato in **Dettagli** |
| *Dividendi…* | **Dividendo**, collegato allo stesso modo |
| *Commissioni…* | **Commissione** |
| *Ritenut…*, *Imposta…*, *Bollo…* | **Imposta** |

Qualsiasi altra operazione — acquisti, vendite e righe bancarie quotidiane come pagamenti con carta o bonifici
incluse — non viene importata: la riga finisce nell'avviso delle righe non riconosciute, e una riga la cui
data o il cui importo non si possono leggere finisce nell'avviso delle righe che non si possono leggere. Entrambi gli avvisi elencano le
righe del file e hanno un link per aprire una issue su GitHub. Le righe vuote e il piè di pagina del report
vengono saltati in silenzio. L'importazione non fallisce mai a causa di queste righe.

Dall'**istantanea del portafoglio**: una **Rettifica** per ogni posizione (la sua quantità, al suo costo fiscale)
e un **Deposito** per il saldo di cassa quando non è zero, tutto alla data dell'istantanea.

## ⚠️ Da sapere

- **Filtra su Operazioni titoli.** Senza quel filtro, ogni pagamento con carta o bonifico del
  periodo compare nell'avviso delle righe non riconosciute.
- **Lo stesso titolo, due nomi.** L'elenco movimenti indica un titolo solamente in testo libero, mentre
  l'istantanea fornisce il suo ISIN. Associa entrambi allo stesso asset nel pannello **Risolvi Asset** di
  [Revisione](how-to/review.md).
- **Importi come scritti.** I movimenti mantengono la valuta della loro colonna **Valuta**, e l'istantanea
  è in euro: nulla viene convertito.
- **Messaggi.** I due avvisi per le righe lasciate fuori sono nella tua lingua. Gli altri messaggi sono in
  italiano, come il report: quello che dice che un elenco movimenti non contiene movimenti titoli da importare,
  e quelli sull'istantanea del portafoglio.

## 🔗 Riferimenti per sviluppatori

→ [Architettura BRIM — note su Intesa Sanpaolo](../../../developer/backend/brim/architecture/plugin_notes.md#plugin-intesa)
