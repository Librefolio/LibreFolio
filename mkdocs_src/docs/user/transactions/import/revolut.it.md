# <img src="https://assets.revolut.com/assets/favicons/favicon-32x32.png" alt=""> Revolut

## 📥 Come esportare

Per esportare lo storico delle transazioni su azioni/criptovalute dall'app Revolut (per Revolut X, vedi [Revolut X](#revolut-x) più avanti):

1. Apri l'**app mobile Revolut** o accedi tramite il client web.
2. Vai alla scheda **Invest** (o Stocks/Crypto).
3. Tocca **... (More)** accanto al saldo del portafoglio, quindi seleziona **Statements**.
4. Seleziona l'account desiderato (ad es. l'account Stocks) e tocca **Transaction Statement**.
5. Imposta l'intervallo di tempo, scegli **CSV** come formato ed esporta. Trasferisci il file sul tuo computer.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <!-- [Segnaposto screenshot: App Revolut - selezione degli estratti conto Invest ed esportazione CSV] -->
</div>

## ⚠️ Insidie comuni

!!! warning "Conto Trading vs conto principale"

    Assicurati di esportare l'estratto conto dal sottoconto **Invest/Trading**. L'estratto conto della carta di debito del conto principale di Revolut usa un formato di file completamente diverso e non può essere interpretato da questo plugin. L'**Estratto conto** di Revolut X è invece un file diverso, ed è supportato: vedi [Revolut X](#revolut-x).

## 📝 Note

- Supporta operazioni su azioni, acquisti e vendite di criptovalute, premi di staking di criptovalute (vedi [Revolut X](#revolut-x)), dividendi pagati, commissioni di custodia e giroconti.
- Gestisce automaticamente importi in più valute nello stesso file.
- **Commissioni.** In un file crypto (quello dell'app Revolut o di Revolut X), una commissione diversa da zero è una **Commissione**
  [collegata](../form.md#linked-charges) al suo acquisto o alla sua vendita. Una commissione di custodia in un estratto conto Invest è una riga a sé, una
  **Commissione** non collegata ad alcuna operazione.
- I trasferimenti tra i tuoi account vengono omessi silenziosamente, poiché non cambiano nulla.

## 🔀 Split azionari {: #stock-splits }

In un file **Invest**, una riga **STOCK SPLIT** con una **Quantity** positiva viene importata come **rettifica** in entrata delle azioni aggiunte (la **Quantity** della riga è il numero di nuove azioni, non il totale dopo lo split), a costo zero.

L'importatore non riesce a distinguere uno split da un regalo o da uno spin-off, quindi segnala la riga. Al termine della procedura guidata di importazione (il passo **Review**) viene indicato il numero di righe che sembrano split, e l'editor bulk mostra un banner, *N righe potrebbero essere split azionari*. Per ogni riga elenca il ticker, le azioni aggiunte e la data. Quando le righe precedenti nel file mostrano quante azioni detenevi prima dello split, mostra anche il **rapporto** risultante (ad esempio 3 per uno split 3-a-1) e le azioni detenute.

Due pulsanti ti permettono di risolvere la questione:

- **Crea l'evento SPLIT e collega** apre il piccolo modulo dell'evento con il tipo già impostato su **Split** e il rapporto compilato con quello suggerito. Puoi modificarlo: digita `3` per uno split 3-a-1, `0.25` per uno split inverso 1-a-4.
- **Collega a un evento esistente** ti permette di scegliere uno degli eventi dell'asset, se hai già creato lo split.

Una volta collegata la riga, la voce nel banner scompare. Ricompare se la riga perde quell'evento, per esempio quando ne cambi l'asset. Se l'asset della riga non è ancora stato scelto, il banner ti chiede di sceglierlo prima. Per maggiori informazioni sugli eventi, vedi [Eventi dell'asset](../../assets/detail/events.md).

!!! note "🔢 Quando il broker arrotonda la quantità"

    A volte i broker arrotondano le azioni che registrano (ad esempio 0.1643 invece di 0.16431924). Se la quantità della riga differisce dal valore ottenuto moltiplicando la tua posizione per (il rapporto meno uno), il banner lo segnala e indica la differenza in azioni. La vista **Lots** segue il rapporto dell'evento, mentre la **dashboard** e il costo medio seguono la quantità della riga. La differenza è piccola, ma dopo aver venduto l'intera posizione potrebbe restare un minuscolo lotto non vendibile.

!!! warning "Collega lo split a un evento Split"

    Finché la riga non è collegata a un evento **Split**, le nuove azioni entrano senza costo e diluiscono il costo medio dell'asset. La vista **Lots** mostra un lotto con costo 0. Se vendi parte della posizione, LibreFolio vende prima i lotti vecchi e costosi al prezzo dopo lo split, quindi vedi una perdita e in seguito un guadagno quando il lotto a costo zero viene esaurito. Un asset senza quotazioni resta inoltre sopravvalutato: le nuove azioni contano a pieno valore, anche se il prezzo non è stato diviso. Collegare l'evento fa sì che il costo segua le vecchie azioni, il che è corretto per uno split. Il file non indica se le azioni provengono da uno split, da un regalo o da uno spin-off, quindi la scelta resta a te.

## 🪙 Revolut X {: #revolut-x }

Revolut X, l'exchange di criptovalute di Revolut, fornisce un **Estratto conto** come file CSV. LibreFolio lo legge con lo stesso plugin: lo carichi come qualsiasi altro file Revolut.

### 📥 Come esportare da Revolut X {: #revolut-x-export }

1. Apri **Revolut X**.
2. Apri **Account** in alto a destra, poi **Documenti ed estratti conto**.
3. Scegli **Estratto conto**.
4. Scegli il periodo e il formato **CSV**.
5. Tornato su quella scheda, apri il file dal link mostrato e salvalo.

Le etichette possono differire leggermente con la lingua del tuo Revolut X. Il nome del file è simile a `revx-account-statement_<from>_<to>_<lang>_….csv`. Qualunque sia la lingua, le sue colonne (`Symbol`, `Type`, `Quantity`, `Price`, `Value`, `Fees`, `Date`) e i suoi tipi restano in inglese.

### 📝 Cosa viene importato {: #revolut-x-imported }

| Tipo nel file | In LibreFolio |
|---|---|
| `Buy`, `Sell` | Un **Acquisto** o una **Vendita** della moneta, per la liquidità della colonna `Value`. Una commissione diversa da zero diventa una **Commissione** collegata alla sua operazione. |
| `Staking reward` | Un **Premio**: le monete che hai ricevuto, senza liquidità. |
| `Stake`, `Unstake` | Non importati, elencati in una nota informativa. |
| Qualsiasi altro tipo (`Send`, `Receive`…) | Non ancora importato, elencato in un avviso con un link per aprire una issue su GitHub. |

**Premi di staking.** Il file non ne indica il valore e LibreFolio non ne inventa mai uno: ogni premio chiede il suo valore alla ricezione, il valore di una singola unità nel giorno in cui è stato ricevuto (non il totale), prima di poter essere importato. Nel workspace bulk, **Riempi dallo storico prezzi** scrive la chiusura dell'asset di quel giorno, per unità, nella valuta del prezzo. Un giorno senza prezzo salvato resta da compilare a mano; i valori possono sempre essere modificati.

**Stake e Unstake.** Queste righe spostano monete dentro o fuori dallo staking: nessuna moneta viene acquistata, venduta o ricevuta e le monete restano tue, quindi le tue posizioni non cambiano. La nota informativa le conta e mostra le righe del file. I premi che lo staking fa maturare vengono importati sulle loro righe.

### 🕛 Date e fusi orari {: #revolut-x-dates }

Revolut X scrive la data con il giorno per primo, con un orario a 24 ore (ad esempio `22 Nov 2026, 01:12:50`), nel tuo fuso orario locale, senza indicarlo. LibreFolio usa il giorno scritto nel file, senza convertirlo.

Una riga datata entro due ore dalla mezzanotte potrebbe cadere il giorno prima o dopo in un altro fuso orario. Queste righe sono elencate in una nota informativa: se il tuo account Revolut è impostato su un altro fuso orario, controlla le loro date. Anche l'esportazione crypto dell'app Revolut scrive orari locali, quindi la stessa nota può comparire anche per essa.

## 🚧 Limiti noti

- **Gli split inversi non vengono importati.** Una riga **STOCK SPLIT** con **Quantity** negativa, pari a zero o mancante (o senza ticker) viene elencata in un avviso ambra, con un link per aprire una issue su GitHub: aggiungila manualmente.
- **Solo file Invest.** Gli split azionari vengono letti negli estratti conto Invest, non in quelli Crypto.
- **I trasferimenti crypto non sono ancora importati.** In un file crypto (quello dell'app Revolut o di Revolut X), `Send`, `Receive` e qualsiasi altro tipo non elencato in [Cosa viene importato](#revolut-x-imported) sono elencati in un avviso con un link per aprire una issue su GitHub: aggiungili manualmente.
- **Qualcosa non torna?** Apri una [issue](https://github.com/Librefolio/LibreFolio/issues) con un file di esempio anonimizzato.

## 🔗 Riferimenti per sviluppatori

→ [Revolut provider — Dettagli di implementazione](../../../developer/backend/brim/providers_list.md)
