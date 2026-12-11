# 📐 PPO — Oscillatore percentuale del prezzo

Il PPO è il cugino del MACD, con modifiche che contano molto nella pratica: esprime lo slancio come **percentuale** del prezzo invece che in unità di prezzo grezze, rendendolo direttamente confrontabile tra asset con livelli di prezzo diversi.

---

## 💡 Significato Finanziario

Una lettura MACD di €2 significa qualcosa di molto diverso per un'azione da €10 rispetto a una da €500. Il PPO rimuove questa ambiguità: un PPO del 2% è il 2% indipendentemente dal prezzo dello strumento, quindi analizzare un intero portafoglio per "quali asset hanno lo slancio più forte in questo momento" diventa significativo con il PPO in un modo che non lo è con il MACD grezzo.

---

## 🔢 Formule Matematiche

1. **Linea PPO** — la differenza tra una media mobile **semplice** veloce e una lenta (il plugin non passa una modalità di media mobile, quindi vale quella predefinita della libreria, la SMA; il MACD usa le EMA), divisa per la media lenta e riscalata in percentuale:

    $$
    PPO_t = 100 \cdot \frac{SMA_{veloce}(C_t) - SMA_{lenta}(C_t)}{SMA_{lenta}(C_t)}
    $$

2. **Linea Segnale** — un livellamento **esponenziale** (EMA) della linea PPO stessa:

    $$
    segnale_t = EMA_{segnale}(PPO_t)
    $$

3. **Istogramma** — il momentum del momentum:

    $$
    Istogramma_t = PPO_t - segnale_t
    $$

---

## ⚙️ Parametri

Il periodo veloce deve essere inferiore al periodo lento; altrimenti il plugin rifiuta la richiesta.

| Parametro | Chiave | Predefinito | Descrizione |
|---|---|---|---|
| Periodo Veloce | `fastPeriod` | 12 | Finestra della media mobile a breve termine (sedute). Intervallo 2–200; deve essere inferiore al periodo lento. |
| Periodo Lento | `slowPeriod` | 26 | Finestra della media mobile a lungo termine (sedute), anche denominatore di normalizzazione del PPO. Intervallo 2–500. |
| Periodo Segnale | `signalPeriod` | 9 | Livellamento EMA applicato alla linea PPO (sedute). Intervallo 2–100. |

---

## 🎛️ Equivalente nell'elaborazione del segnale — Filtro passa-banda a guadagno normalizzato

L'uscita passa-banda del MACD (vedi [MACD](macd.md)) ha un'ampiezza che scala con il livello assoluto dell'ingresso. Il PPO divide un'uscita passa-banda analoga (media mobile veloce meno lenta) per una stima passa-basso del livello del segnale stesso ($SMA_{lenta}$) — questo è esattamente il **Controllo Automatico del Guadagno (AGC)**, una tecnica standard nell'elaborazione del segnale per mantenere l'ampiezza dell'uscita di un filtro confrontabile indipendentemente dal livello DC dell'ingresso.

```mermaid
flowchart LR
    C["💹 Chiusura"] --> EF["📉 SMA veloce"]
    C --> ES["📉 SMA lenta"]
    EF --> DIFF["➖ SMA veloce − SMA lenta"]
    ES --> DIFF
    DIFF --> AGC["🎚️ ÷ SMA lenta ×100 (AGC)"]
    AGC --> PPO["📐 Linea PPO"]
    PPO --> SIG["🔁 EMA(signalPeriod)"]
    PPO --> HIST["📊 Istogramma = PPO − Segnale"]
    SIG --> HIST
```

!!! info "Stessi incroci, scala diversa"

    Ogni regola di incrocio che si applica al MACD (la linea incrocia il segnale,
    l'istogramma cambia segno) si applica allo stesso modo al PPO — cambiano solo
    le unità, da prezzo a percentuale. Usa il PPO invece del MACD ogni volta che
    confronti lo slancio *tra* strumenti diversi; usa il MACD quando lavori su un
    singolo strumento nelle sue unità native.

:material-link: [Percentage Price Oscillator su StockCharts](https://school.stockcharts.com/doku.php?id=technical_indicators:price_oscillators_ppo){ target="_blank" }
