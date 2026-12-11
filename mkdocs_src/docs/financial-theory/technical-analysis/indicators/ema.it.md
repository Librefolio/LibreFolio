# 📉 EMA — Media Mobile Esponenziale

L'EMA segue il **trend** attenuando il rumore dei prezzi da seduta a seduta e attribuendo maggior peso alle osservazioni recenti rispetto a quelle più lontane.

---

## 💡 Significato finanziario

I trader sovrappongono EMA di periodi diversi su un grafico dei prezzi: quando un'EMA a periodo breve incrocia *verso l'alto* un'EMA a periodo lungo, segnala un momentum rialzista (un "golden cross"); l'incrocio opposto segnala un rallentamento ("death cross").

Sul grafico dell'asset l'EMA è tracciata sopra il prezzo, nello stesso pannello:

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="detail-signals-ema" alt="Grafico dell'asset con una sovrapposizione EMA"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🔢 Formula matematica

L'EMA è definita dalla ricorrenza del primo ordine:

$$
EMA_t = \alpha \cdot P_t + (1 - \alpha) \cdot EMA_{t-1}
$$

dove $P_t$ è il prezzo di chiusura al tempo $t$ e $\alpha$ è il **coefficiente di smorzamento**.

**Corrispondenza $N$ → $\alpha$.**
I trader specificano un "periodo" $N$ (in sedute). Il coefficiente si ricava eguagliando l'*età media* dei dati tra un'EMA e una media mobile semplice (SMA) della stessa finestra:

$$
\text{Age}_{SMA} = \frac{N-1}{2}, \qquad
\text{Age}_{EMA} = \frac{1-\alpha}{\alpha}
$$

Eguagliandole:

$$
\alpha = \frac{2}{N+1}
$$

Ad esempio, $N = 14 \implies \alpha = 2/15 \approx 0.133$.

**Avvio e stabilizzazione.**
La ricorrenza necessita di un valore iniziale. LibreFolio calcola l'EMA con pandas-ta-classic, che delega a TA-Lib. La serie **non ha alcun valore per le prime $N-1$ sedute** (vengono restituite come mancanti, mai riempite), e l'EMA inizia alla seduta $N$. Poiché l'influenza di quel valore iniziale svanisce solo gradualmente, il backend richiede una cronologia aggiuntiva affinché l'EMA possa stabilizzarsi: sono necessari almeno $N$ punti e ne vengono richiesti $6N$ in totale (una tolleranza di stabilizzazione di $10^{-6}$ sul valore normalizzato). Con cronologie molto brevi i primi valori visibili possono quindi dipendere ancora dal valore iniziale.

---

## ⚙️ Parametri

| Parametro | Chiave | Predefinito | Descrizione |
|---|---|---|---|
| Periodo ($N$) | `period` | 14 | Finestra di lookback in sedute. Più alto → più smorzato, più lento. |
| Offset | `offset` | 0 | Spostamento verticale in % del valore base. |

---

## 🎛️ Equivalente nell'elaborazione dei segnali — filtro passa-basso IIR del primo ordine

La ricorrenza $y[n] = \alpha\,x[n] + (1-\alpha)\,y[n-1]$ è esattamente un **filtro passa-basso IIR (Infinite Impulse Response) del primo ordine**. La sua funzione di trasferimento nel dominio $z$ è:

$$
H(z) = \frac{\alpha}{1 - (1-\alpha)\,z^{-1}}
$$

La frequenza di taglio a $-3\,\text{dB}$ (normalizzata) è:

$$
\omega_c = \cos^{-1}\!\left(1 - \frac{\alpha^2}{2(1-\alpha)}\right)
$$

Quando $\alpha$ è piccolo ($N$ grande) la banda passante si restringe drasticamente, attenuando tutto tranne la componente DC (il trend di lungo periodo).

!!! tip "Posizione del polo"

    L'unico polo si trova in $z = 1-\alpha$. Per $N = 200$, $\alpha \approx 0.01$, quindi
    il polo è in $z = 0.99$ — estremamente vicino al cerchio unitario, il che spiega lo
    smorzamento marcato e l'elevato ritardo di gruppo.

:material-link: [EMA su Wikipedia](https://en.wikipedia.org/wiki/Exponential_smoothing){ target="_blank" }
