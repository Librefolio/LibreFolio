# ⚖️ Allinea con la banca {: #align-with-the-bank }

LibreFolio detiene la stessa liquidità e le stesse quote della banca? Alcune banche dichiarano i propri saldi nei file che importi, come un set di report di [Danske Bank](../danske-bank/index.md) o [Crédit Agricole](../credit_agricole/index.md). Dopo **Revisione**, **Importa N transazioni** può quindi aprire **Allinea con la banca**. Confronta ciò che LibreFolio deterrà con ciò che dichiara la banca e propone ciò che colma la differenza.

---

## 🎯 I punti confrontati {: #points }

Ogni punto è un giorno in cui la banca dichiara la tua liquidità e, talvolta, attesta le quote di alcune posizioni.

| Scheda | Il giorno | Corretto? |
|---|---|---|
| **Punto di partenza** | Il giorno prima dello storico che i tuoi file riescono a ricostruire; quanto è accaduto prima è riassunto lì | Sì |
| **Dopo il buco** | La fine di un periodo che i tuoi file non coprono del tutto, quando mostrano che qualcosa si è mosso al suo interno | Sì |
| **Verifica a fine periodo** | Qualsiasi altro saldo dichiarato dai file | Mai: mostra **Torna** o **Non torna** |

Se LibreFolio possiede già lo storico di un punto, da un'importazione precedente o inserito a mano, il confronto non trova alcuna differenza e non propone nulla.

!!! example "Un punto di partenza"

    I tuoi file iniziano il 1° marzo. La banca dichiara 2.000 € la sera del 28 febbraio, e i tuoi file attestano che detenevi 40 quote di un fondo. Se LibreFolio non ha ancora nulla per quel broker, propone un **Deposito** di 2.000 € e una **Rettifica** di 40 quote, entrambi il 28 febbraio.

## 🃏 Rivedi le correzioni {: #review-the-corrections }

Le correzioni proposte sono di due tipi:

- un **Deposito** o un **Prelievo** che porta la liquidità al saldo della banca;
- una **Rettifica** per ogni posizione attestata dai tuoi file.

1. Le schede in alto mostrano ciascun punto. Fai clic su una per vedere il suo confronto e le sue correzioni; fai clic di nuovo per vederle tutte.
2. Le correzioni, contrassegnate con `gap_fix`, sono **selezionate per impostazione predefinita**: deseleziona quelle che non vuoi, poi fai clic su **Continua**.
3. Nell'editor, inserisci il **costo per quota** di ogni posizione contrassegnata con *costo da inserire*: il sito della banca mostra il prezzo medio di acquisto di ciascuna posizione. **Salva Tutto** attende che tu lo inserisca.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-gapfix-step" alt="Allinea con la banca, con le schede dei punti sopra le correzioni gap_fix" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Il passo si apre **solo quando c'è qualcosa da mostrare**, quindi di solito non dopo un'importazione annuale che si sovrappone a quella precedente. Se il confronto fallisce, puoi fare clic su **Continua** senza correzioni.

??? info "Operazioni effettuate ma non ancora pagate"

    LibreFolio registra un'operazione il giorno in cui l'hai effettuata, mentre il saldo della banca cambia solo quando l'operazione viene pagata. Perciò ogni confronto conta le operazioni importate già effettuate ma non ancora pagate a quella data.

## 🏦 Dove cade ogni punto {: #per-bank }

I file di ciascuna banca dichiarano saldi diversi, quindi i punti cadono in giorni diversi:

| | [Danske Bank](../danske-bank/index.md) | [Crédit Agricole](../credit_agricole/index.md) |
|---|---|---|
| **Punto di partenza** | Il giorno prima del primo giorno dell'export dei titoli, che copre al massimo un anno | L'inizio dell'export del conto |
| **Dopo il buco** | Un periodo non coperto da alcun export dei titoli, mentre l'estratto del conto mostra operazioni al suo interno | Un [mese senza file di conto](../credit_agricole/index.md#month-without-account-file) |
| **Verifica a fine periodo** | Il più arretrato dei due giorni: la fine dell'ultimo periodo dei titoli e l'ultimo giorno coperto dall'estratto del conto | Ogni saldo di chiusura (`Saldo Finale`) e la liquidità indicata nell'intestazione del file dei titoli |
| **Quote attestate da** | Un dividendo, la vecchia riga di uno scorporo o una vendita di più quote di quelle acquistate | Un trasferimento da un altro dossier, al punto di partenza |

## ✅ Verifica a fine periodo {: #end-of-period-check }

Una verifica **non viene mai corretta**: la tua prossima importazione porta le operazioni degli ultimi giorni. Se non corrisponde, aggiungi a mano il movimento che l'importazione ha tralasciato (il dettaglio del set in **Analizza** dice cosa ha letto).

## 🕳️ Lacune {: #gaps }

Una **lacuna** è un periodo che i tuoi file non coprono, mentre i saldi ai due estremi mostrano che qualcosa si è mosso al suo interno: hai saltato più di un anno oppure hai lasciato un buco tra due export. La scheda del set te lo segnala.

- Se la banca dispone ancora di quel periodo, **esportalo e caricalo insieme agli altri**: i saldi allora tornano a quadrare e la correzione scompare.
- Se non puoi, mantieni la correzione **Dopo il buco**: la tua liquidità corrisponderà quindi a quella della banca. I titoli acquistati o venduti nella lacuna vanno verificati sul sito della banca e corretti a mano.

## 🔁 Correzioni importate in precedenza {: #earlier-corrections }

Se un nuovo set copre la data di una correzione `gap_fix` importata in precedenza, elimina quella correzione dopo l'importazione, come chiede la scheda del set, altrimenti la liquidità viene contata due volte.

## ⚠️ Limiti {: #limits }

- **Titoli che non compaiono mai**: un titolo che non si è mosso nei tuoi file e non ha pagato dividendi non può essere visto. Controlla le tue posizioni sul sito della banca e aggiungi a mano quelle mancanti.
- **Capitale investito**: una rettifica negativa di una posizione rimuove quote senza ridurre il tuo capitale investito.
- **Nessun ritorno indietro nel tempo**: un export più vecchio dello storico che LibreFolio detiene per il broker non viene importato; la scheda del set lo indica.

<nav class="lf-step-nav" markdown>
[← Passaggio 4: Revisione](review.md){ .lf-step-nav__prev }
[Il workspace bulk →](../../bulk-workspace.md){ .lf-step-nav__next }
</nav>
