# <img src="https://www.xtb.com/favicon.ico" alt=""> XTB

!!! warning "Alpha — sviluppata con il contributo di un utente, in fase di rifinitura"

    Questo plugin è una **prima versione**, creata a partire da un report History XTB reale, condiviso nella
    [issue #86](https://github.com/Librefolio/LibreFolio/issues/86): conteneva depositi e acquisti di ETF tramite un
    piano di investimento. Vendite, dividendi, imposte e interessi seguono le stesse regole ma non sono ancora stati visti
    in un report reale: controllali nell'anteprima di importazione e segnala qualsiasi anomalia.

LibreFolio importa il **report History** di XTB, il file Excel (`.xlsx`) che XTB genera dalla piattaforma desktop e
dall'app mobile.

## 📥 Come esportare

XTB genera il report su richiesta e lo conserva in un elenco, dal quale puoi scaricarlo. I passaggi sono gli stessi sulla
piattaforma desktop e nell'app: scegli il tuo dispositivo qui sotto. I dati personali sono oscurati nelle schermate.

=== "Desktop"

    **Passo 1 — Apri History e clicca Export**

    In **My Trades**, apri la scheda **History** (il cerchio), poi clicca **Export** in alto a destra (la freccia).

    ![XTB desktop — My Trades con la scheda History cerchiata e il pulsante Export indicato da una freccia](../../../static/broker-guides/xtb/xtb_desktop_1.png){ style="border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

    **Passo 2 — Crea un nuovo report**

    La finestra **History reports** elenca i report generati in precedenza (ciascuno può essere scaricato di nuovo).
    Clicca **New report**.

    ![XTB desktop — finestra History reports, il pulsante New report indicato da una freccia](../../../static/broker-guides/xtb/xtb_desktop_2.png){ style="max-height: 520px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

    **Passo 3 — Scegli il periodo e genera il report**

    Imposta **From** e **To**, lascia selezionato il tuo conto e clicca **Generate**. Per importare tutta la
    cronologia, imposta **From** al giorno in cui hai aperto il conto.

    ![XTB desktop — finestra New report con le date From e To sottolineate e il pulsante Generate indicato da una freccia](../../../static/broker-guides/xtb/xtb_desktop_3.png){ style="max-height: 520px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

    **Passo 4 — Scaricalo**

    Quando il report è pronto, clicca **Download report**. XTB salva un file `.xlsx` il cui nome inizia con la valuta
    del conto, ad esempio `EUR_12345678_2025-01-01_2026-11-20.xlsx`.

    ![XTB desktop — report pronto, il pulsante Download report indicato da una freccia](../../../static/broker-guides/xtb/xtb_desktop_4.png){ style="max-height: 520px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

=== "Mobile"

    **Passo 1 — Apri il tuo profilo**

    Nella schermata **Markets**, tocca il pulsante del profilo in alto a sinistra (la freccia).

    ![XTB app — schermata Markets, il pulsante del profilo in alto a sinistra indicato da una freccia](../../../static/broker-guides/xtb/xtb_mobile_1.png){ style="max-height: 560px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

    **Passo 2 — Apri All operations history**

    Nel menu del profilo, tocca **All operations history** (il cerchio).

    ![XTB app — menu del profilo, la voce All operations history cerchiata](../../../static/broker-guides/xtb/xtb_mobile_2.png){ style="max-height: 560px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

    **Passo 3 — Tocca il pulsante di download**

    Nella schermata **History**, tocca il pulsante di download in alto a destra (il cerchio).

    ![XTB app — schermata History, il pulsante di download in alto a destra cerchiato](../../../static/broker-guides/xtb/xtb_mobile_3.png){ style="max-height: 560px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

    **Passo 4 — Crea un nuovo report**

    **History reports** elenca i report generati in precedenza. Tocca **New report**.

    ![XTB app — elenco History reports, il pulsante New report indicato da una freccia](../../../static/broker-guides/xtb/xtb_mobile_4.png){ style="max-height: 560px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

    **Passo 5 — Scegli il periodo e genera il report**

    Scegli un intervallo (**All** importa tutta la cronologia) oppure imposta **Date from** e **Date to**, lascia
    selezionato il tuo conto e tocca **Generate report**.

    ![XTB app — schermata New report con i campi Date from e Date to sottolineati e il pulsante Generate report indicato da una freccia](../../../static/broker-guides/xtb/xtb_mobile_5.png){ style="max-height: 560px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

    **Passo 6 — Scaricalo**

    Quando il report è pronto, tocca **Download report** e invia il file `.xlsx` al dispositivo su cui usi LibreFolio.

    ![XTB app — report pronto, il pulsante Download report indicato da una freccia](../../../static/broker-guides/xtb/xtb_mobile_6.png){ style="max-height: 560px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

Poi carica il file su LibreFolio: vedi la **[Guida all'importazione](how-to/index.md)**. Caricalo così come XTB l'ha
salvato, senza aprirlo e salvarlo di nuovo.

## 🔄 Cosa viene importato

Il report ha tre fogli. LibreFolio legge le transazioni solo da **Cash Operations**: **Closed Positions** ripete le
vendite già elencate lì, mentre **Open Positions** è un'istantanea di oggi, usata per la valuta del conto e come
verifica.

| In **Cash Operations** (**Type**) | Importato come |
|:----------------------------------|:------------|
| *Stock purchase* | **Acquisto**: la quantità dal commento (`OPEN BUY 0.1941 @ 168.22`), l'importo così come scritto |
| *Stock sale* | **Vendita** |
| *Deposit* / *Withdrawal* | **Deposito** / **Prelievo** |
| *Dividend* | **Dividendo** |
| *Withholding tax*, *Free funds interests tax* | **Imposta** |
| *Free funds interests* | **Interesse** |
| *Commission*, *Fee* | **Commissione** |
| *Subaccount transfer* | Non importato (vedi sotto) |

Qualsiasi altro tipo (risultati CFD, swap, spin-off, trasferimenti verso un altro conto XTB…) viene escluso, e un
avviso ambra elenca quelle righe con un link per aprire una issue su GitHub.

**Segni come scritti.** LibreFolio mantiene il segno di ogni **Amount**, non lo inverte mai. Una *Withholding tax* con
importo positivo è un rimborso d'imposta: viene importata come **Interesse** «Tax refund», sullo stesso strumento, così
conta nei tuoi guadagni, e una nota blu elenca quelle righe. Una riga il cui segno non è compatibile con il suo tipo in
nessun altro modo (un dividendo o un interesse negativo, ad esempio una correzione, oppure una commissione
positiva) viene esclusa ed elencata nell'avviso ambra, così puoi verificarla.

## ⚠️ Da sapere

- **Valuta del conto.** Ogni importo del report è nella valuta del tuo conto, anche per un ETF quotato in dollari:
  XTB l'ha già convertito. LibreFolio prende la valuta dal foglio **Open Positions** e registra ogni riga in quella
  valuta, senza conversione.
- **Esecuzioni parziali.** Un commento come `OPEN BUY 2/2.1541 @ 151.66` significa 2 unità di un ordine da 2.1541,
  eseguito in più parti: ogni parte è un **Acquisto** a sé stante, con il proprio importo.
- **Piani di investimento.** Un conto XTB ha dei sottoconti: **My Trades** e **Investment Plans**. Un deposito arriva
  su My Trades e si sposta subito nel piano, come due righe *Subaccount transfer* (una in uscita, una in entrata). Il
  denaro non lascia mai il tuo conto, quindi LibreFolio esclude entrambe le righe. Una riga di trasferimento senza la
  riga opposta viene elencata nell'avviso ambra.
- **Posizioni aperte prima del report.** Se la quantità aperta di un ETF in **Open Positions** differisce da quella che
  risulta dalla somma degli acquisti e delle vendite del report, una nota blu lo segnala: il report non inizia
  abbastanza indietro. Generalo di nuovo dal giorno in cui hai aperto il conto (nell'app: **All**).
- **Date.** XTB scrive ogni orario in UTC; LibreFolio registra ogni operazione in quel giorno.
- **Solo il report Excel.** LibreFolio non legge il CSV *Cash Operations* di xStation 5
  (`ID;Type;Time;Symbol;Comment;Amount`), che XTB non offre più: genera il report Excel e caricalo così com'è.

??? info "Dati da una versione precedente"

    Le transazioni che una versione precedente ha importato da quel CSV restano come sono. Per evitare di contarle due
    volte, genera il report dal giorno successivo all'ultima transazione importata, oppure elimina le transazioni XTB create
    da quel CSV e importa tutta la cronologia dal report.

## 🔗 Riferimenti per sviluppatori

→ [Elenco dei provider BRIM](../../../developer/backend/brim/providers_list.md)
