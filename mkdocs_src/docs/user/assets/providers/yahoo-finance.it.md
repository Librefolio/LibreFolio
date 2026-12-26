# <img src="https://s.yimg.com/cv/apiv2/myc/finance/Finance_icon_0919_250x252.png" alt=""> Yahoo Finance

Yahoo Finance copre azioni, ETF, fondi, indici e criptovalute dalle borse di tutto il mondo e puoi
cercarlo per nome o per ticker.

## 🔍 Cosa offre

- **Prezzo corrente**: l'ultimo prezzo riportato da Yahoo per il ticker — su alcune borse è
  in ritardo.
- **Storico**: valori giornalieri di apertura, massimo, minimo, chiusura e volume, fino a dove arriva Yahoo. Le chiusure sono salvate
  come le fornisce la borsa, senza la rettifica per i dividendi pagati successivamente (uno split è già
  nelle chiusure di Yahoo ed è registrato come evento).
- **Dividendi e split**: registrati come eventi dell'asset. Per una linea di Londra quotata in pence, il dividendo è
  salvato in sterline (1,95 pence equivalgono a 0,0195 GBP).
- **Ricerca**: per nome o per ticker.
- **Dettagli**: tipo, valuta, ticker e, quando Yahoo lo ha, l'ISIN. La descrizione, il settore
  e la distribuzione settoriale di un fondo sono i [dati di profilo](../detail/profile/index.md) dell'asset, che
  l'arricchitore Yahoo legge.

## ✏️ Come configurarlo

**Cerca Online** lo configura per te. Manualmente, in **Assegnazione Provider**, scegli
**Yahoo Finance**, imposta **Tipo Identificativo** su **TICKER** e digita il ticker come **Identificativo**.
Non c'è altro da compilare.

| Asset | Ticker |
|-------|--------|
| Apple Inc. | `AAPL` |
| Vanguard FTSE All-World (Xetra) | `VWCE.DE` |
| iShares Core S&P 500 (Milano) | `CSSPX.MI` |
| Bitcoin in dollari USA | `BTC-USD` |

Fuori dagli Stati Uniti, aggiungi al ticker il suffisso della borsa: `.DE` per Xetra, `.MI` per Milano, `.AS` per
Amsterdam.

Molte linee di Londra (suffisso `.L`) sono quotate in pence, che Yahoo riporta con la valuta `GBp`.
LibreFolio memorizza la valuta come `GBP` e i prezzi come li fornisce Yahoo, in pence, quindi un
asset di questo tipo richiede che il campo **Unità per singolo prezzo** sia impostato a 100, altrimenti il suo valore risulta 100 volte troppo alto. Quando
Yahoo riporta `GBp`, selezionando la linea in **Cerca Online** si imposta 100, con una nota sotto il campo,
e **Chiedi al Provider** lo propone se il campo indica diversamente
([Controlla i dati del provider](../create-edit/provider.md#provider-data-comparison)).

## ⚠️ Limiti

- **ISIN** funziona anch'esso come **Tipo Identificativo**, ma solo quando Yahoo riesce ad abbinarlo a un ticker: preferisci
  il ticker.
- **Limitazione nota: gli split.** Dopo uno split Yahoo riscrive le chiusure passate (e i dividendi) in base al
  nuovo numero di azioni. Per lo split 4:1 di Apple del 31 agosto 2020, la chiusura del 28 agosto 2020 è indicata come
  124,81 invece dei 499 che era realmente. Così il valore di una posizione nei giorni precedenti a uno split può risultare
  diviso per il rapporto di split (10 azioni × 124,81 = 1.248 invece di 4.990), e il rendimento salta il
  giorno dello split. LibreFolio salva queste chiusure così come Yahoo le fornisce.
- Yahoo può limitare la frequenza delle richieste: LibreFolio allora lo mette in pausa per un po' e continua a mostrare gli
  ultimi prezzi salvati. Alcuni ticker hanno giorni mancanti.

??? info "Dati da una versione precedente"

    Le chiusure di un asset Yahoo salvate da una versione precedente conservano la rettifica per i dividendi del giorno in cui
    sono state lette, e i dividendi di una linea in pence sono in pence. Nulla li riscrive da solo: nella pagina Asset, imposta il periodo
    su **Tutti** e clicca il pulsante ⟳ (**Sincronizza prezzi**) sulla scheda dell'asset. Un dialogo avvisa prima di sostituire i
    prezzi salvati, poi l'intero storico viene riletto da zero. Questo non cambia il
    comportamento sugli split descritto sopra.

## 🔗 Correlati

- 🔌 **[Provider asset](index.md)** — Confronta i provider
- 🛠️ **Per gli sviluppatori: [Yahoo Finance Provider](../../../developer/backend/assets/provider_yahoo_finance.md)** — Richieste, caching ed eventi
