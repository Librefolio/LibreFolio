# <img src="https://traderepublic.com/favicon.ico" alt=""> Trade Republic

LibreFolio importa l'**Esportazione transazioni** di Trade Republic, il file CSV che Trade Republic
offre da aprile 2026 per i tracker di portafoglio. Questa guida nasce da un'esportazione reale condivisa da [valeriomicacchi-cpu](https://github.com/valeriomicacchi-cpu): grazie!

## 📥 Come esportare

Gli screenshot qui sotto provengono dal sito di Trade Republic, in italiano. I dati personali sono oscurati.

### Passaggio 1 — Apri il tuo profilo

Accedi al sito di Trade Republic e clicca il pulsante rotondo con la tua iniziale, in alto a destra (la freccia).

![Trade Republic — la barra superiore del sito, il pulsante rotondo del profilo in alto a destra indicato da una freccia](../../../static/broker-guides/traderepublic/TradeRepublic_1.png){ style="border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

### Passaggio 2 — Apri gli estratti conto

Nel pannello del profilo, sotto **Servizi**, clicca **Estratti conto**.

![Trade Republic — pannello del profilo, la voce Estratti conto cerchiata](../../../static/broker-guides/traderepublic/TradeRepublic_2.png){ style="max-height: 520px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

### Passaggio 3 — Scegli l'esportazione transazioni

Nell'elenco, clicca **Esportazione transazioni** («Esportazione CSV per strumenti di monitoraggio»).

![Trade Republic — elenco Estratti conto, la voce Esportazione transazioni cerchiata](../../../static/broker-guides/traderepublic/TradeRepublic_3.png){ style="max-height: 460px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

### Passaggio 4 — Scegli il periodo e crea il file

Imposta **Inizio periodo** e **Fine periodo**, poi clicca **Crea**. Trade Republic scarica
il file CSV: importalo in LibreFolio così com'è, seguendo la **[Guida all'importazione](how-to/index.md)**.

![Trade Republic — finestra Esportazione transazioni, l'inizio e la fine del periodo e il pulsante Crea indicati](../../../static/broker-guides/traderepublic/TradeRepublic_4.png){ style="max-height: 360px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

!!! tip "Aperto in Excel? Funziona lo stesso"

    Se hai aperto il file in Excel e l'hai salvato di nuovo, ogni riga potrebbe finire dentro un'unica cella tra virgolette.
    LibreFolio riconosce anche quella forma e legge le stesse righe.

## 📝 Cosa importa LibreFolio

Ogni riga del file riporta il proprio **importo**, la propria **commissione** e la propria **imposta** in colonne separate. LibreFolio trasforma
ciascuno di essi in una transazione a sé, con il valore scritto nel file:

| Nel file | In LibreFolio |
|---|---|
| Un acquisto o una vendita (fondi, azioni, cripto) | **Acquisto** o **Vendita**, più una **Commissione** e un'**Imposta** sullo stesso asset quando la riga le riporta |
| Un pagamento di interessi | **Interesse** (lordo), più un'**Imposta** per la ritenuta |
| Un dividendo o una distribuzione | **Dividendo** (lordo), più un'**Imposta** per la ritenuta |
| Imposta di bollo (*TAX_OPTIMIZATION*) | **Imposta** |
| Un'imposta restituita (un'imposta positiva) | **Interesse** denominato «Tax refund»: fa parte del rendimento del tuo investimento |
| Cripto ricevute gratuitamente (una ricompensa di staking) | **Ricompensa**: le cripto che hai ricevuto, senza contanti, valutate al prezzo scritto nel file. La sua imposta (la riga *Staking Reward for*) è [collegata a essa](../form.md#linked-charges), quando è l'unica ricompensa di quel giorno |
| Un trasferimento in entrata, un trasferimento in uscita, un pagamento con carta | **Deposito**, **Prelievo** |

- **La commissione e l'imposta di una riga** sono [collegate](../form.md#linked-charges) alla transazione di quella riga: un acquisto, una
  vendita, un interesse, un dividendo, un deposito o un prelievo. Una riga che è solo una commissione o un'imposta, e l'imposta di bollo
  (*TAX_OPTIMIZATION*), restano una **Commissione** o un'**Imposta** a sé stanti. Oneri già salvati senza collegamento: [Oneri da un'importazione](../linked-charges/index.md#import).
- **La data** di ogni transazione è il giorno nella colonna `date` del file, il giorno dell'operazione.
- **La valuta** è quella di ogni riga; LibreFolio non converte mai gli importi.
- Le **cripto** mantengono il loro ticker (per esempio `ETH`); gli altri titoli il loro ISIN.
- **Le righe con data successiva a oggi** non sono ancora regolate: vengono lasciate fuori, elencate in una nota blu e arriveranno con la prossima
  esportazione.
- **Le righe che LibreFolio non importa ancora** — operazioni societarie (split, fusioni), scadenze di obbligazioni, Saveback, regali, un
  dividendo stornato, una commissione positiva — sono elencate in un avviso ambra durante l'importazione, con un link per aprire una segnalazione su
  GitHub. Aggiungile a mano se ti servono.
- **Le righe di un altro conto**, come un conto *JUNIOR* di un minore, vengono ignorate ed elencate in una nota blu: esporta quel
  conto dal suo login e importalo in un broker a sé.

## 🗂️ Il vecchio CSV olandese

LibreFolio legge ancora un vecchio CSV separato da punto e virgola con colonne in olandese (`Datum`, `Transactietype`, `Waarde (netto)`,
`Kosten`, `Belasting`…). Trade Republic non l'ha mai offerto: è scritto dallo strumento della community **pytr**, e il supporto di LibreFolio
è stato costruito su un esempio trovato online, mai verificato contro un'esportazione reale. Preferisci l'Esportazione transazioni qui sopra.

- **Le colonne delle commissioni e delle imposte (*Kosten*, *Belasting*) non vengono importate**: la riga stessa viene importata, e un avviso ambra
  elenca le righe che hanno una commissione o un'imposta, con un link per aprire una segnalazione su GitHub.
- **Non sei sicuro che il valore netto sia davvero netto**: vedi [Verifica l'importo netto](#check-the-net-amount) qui sotto.

### 🔍 Verifica l'importo netto {: #check-the-net-amount }

!!! warning "Non sappiamo se il valore netto include già la commissione e l'imposta"

    Nel CSV olandese, LibreFolio importa ogni acquisto o vendita con la colonna **`Waarde (netto)`** ("valore netto") come liquidità. **Non sappiamo** se quel valore contenga già la commissione (**`Kosten`**) e l'imposta
    (**`Belasting`**) della riga.

    Un esempio semplice: acquisti azioni e Trade Republic applica una commissione di 1,00 EUR.

    - **Se il valore netto include già la commissione** (per esempio 101,00 EUR, di cui 1,00 è la commissione),
      l'acquisto è già corretto. Aggiungere a mano la commissione di 1,00, come suggerisce l'avviso ambra,
      significherebbe contarla **due volte**.
    - **Se il valore netto non include la commissione** (mostra 100,00 EUR), la liquidità dell'acquisto è inferiore di 1,00 EUR e la commissione va aggiunta a mano.

    Lo stesso ragionamento vale per una vendita e per l'imposta.

**Cosa verificare, prima di aggiungere qualsiasi cosa:**

1. Scegli un acquisto o una vendita che abbia una commissione o un'imposta (l'avviso ambra elenca le righe interessate).
2. Confrontalo con il tuo **estratto conto** o con il totale mostrato dall'app di Trade Republic:
   la liquidità uscita dal tuo conto (o entrata, per una vendita) corrisponde a quella che LibreFolio mostra per
   quella riga?
3. Se i due valori **coincidono**, la commissione è già inclusa: **non** aggiungerla. Se LibreFolio mostra **meno**
   del movimento di cassa reale, aggiungi a mano **Kosten** e **Belasting** come transazioni separate di Commissione e Imposta.

Hai trovato un problema? [Apri una segnalazione](../../../community/contribute.md) — i contributi sono benvenuti!
