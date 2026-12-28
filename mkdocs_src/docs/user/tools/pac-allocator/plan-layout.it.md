# 🗂️ Come è strutturato un piano

**Allocazione per voce** e **Piano operativo** sono aperti all'inizio; le altre sezioni si aprono su richiesta. **Espandi tutto** e
**Comprimi tutto** agiscono su di esse insieme.

1. **Cifre chiave**: **Base degli obiettivi**, **Investito dopo**, **Rimasto in cassa**, **Cassa scelta**, **Costi e commissioni**
   e **Ordini**, ciascuna con un **?** che la spiega. Sotto la maggior parte di esse, le parti che le compongono. Accanto,
   il riquadro **Calcolo**: quanto ha lavorato l'ottimizzatore, con i suoi limiti e, dal secondo
   giro, il numero di **Giri**.
2. **Allocazione per voce**: per ogni Asset, e per ogni cassa con un obiettivo, la sua **Quota obiettivo** accanto alla sua **Quota finale**, il suo **Valore ideale**,
   il suo **Valore finale** e il suo **Scarto dall'ideale**. Due ultime righe, **Cassa libera** e **Costi della base**, chiudono
   il 100 % della base. Quando una voce ha un limite, compaiono le colonne **Minimo** e **Massimo**.
    - Con un obiettivo, la riga [**Tutta la cassa**](cash-targets.md#all-the-cash) prende il posto di **Cassa libera**.
    - Con soli limiti, **Tutta la cassa** è una riga in più, fuori dal 100 %, con il suo valore finale e i suoi limiti.
    - Le righe di cassa senza obiettivo possono mostrare gli stessi soldi più di una volta: lo dice una riga sotto la tabella.
3. **Piano operativo**: i passaggi da seguire, in ordine: la liquidità (**Liquidità disponibile**, **Trasferimento**, **Deposito**),
   i cambi valuta che fai tu stesso, poi una tabella di ordini per Broker. Una conversione che il Broker effettua quando acquisti
   compare sopra i suoi ordini come **Conversione automatica**.
4. **Esposizioni – ideale vs reale**: mappe e barre per paese, tipo e settore, dalle composizioni degli Asset.
   Non cambiano il piano.
5. **Saldi per Broker e valuta**: come si muove ogni saldo di cassa e cosa resta.
6. **Prova e solver**: i badge Esito, Prova e Arresto, il valore esatto del punteggio, i criteri di spareggio nel loro
   ordine, le fasi del solver e i tempi. **Prova e tempi**, in cima al risultato, la apre.

!!! example "Leggere una riga di Allocazione per voce"

    La base degli obiettivi è 1.000,00 EUR e un ETF ha un obiettivo del 60 %. Il suo **Valore ideale** è 600,00; il piano
    acquista 11 unità a 52,00, quindi il suo **Valore finale** è 572,00 e il suo **Scarto dall'ideale** −28,00.

Senza un piano (**Infattibile con questi vincoli** o **Nessun piano entro i limiti**), **Prova e solver** è
l'unica sezione, e le cifre chiave mostrano solo il riquadro **Calcolo**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-result-plan" alt="Il Piano operativo: passaggi numerati, prima i giroconti e il deposito che portano la liquidità a un Broker, poi un cambio valuta con il suo tasso, ciascuno con il suo importo; poi gli ordini di quel Broker, con Istruzione, Prezzo, Importo dell'ordine e Commissione; e gli ordini del Broker successivo">
</div>

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="tools" data-name="pac-result-proof" alt="La sezione Prova e solver: i badge Esito, Prova e Arresto; il valore esatto del Punteggio, con il suo λ, la Distanza in denaro e i Costi e commissioni; i criteri di spareggio in ordine, Meno operazioni, Priorità di Broker e fonti e un ordine fisso di Asset e Broker; la tabella Stadi del solver; i Tempi del backend; e Come si distribuisce il tempo, una barra delle fasi del calcolo">
</div>

## 🔎 Un ordine nel dettaglio

Clicca un ordine, o il suo pulsante **Dettaglio**. Il dettaglio mostra l'istruzione, la quantità, i prezzi usati (fonte,
mid e con il margine sul prezzo), l'addebito di liquidità e la commissione, le conversioni che lo pagano e la priorità, il limite
e i minimi della sua route d'ordine. **Mostra provenienza** elenca da dove viene ogni valore, **Copiato** o **Manuale**, con data e ora.

---

<nav class="lf-step-nav" markdown>
[← 5. Leggere il risultato](result.md){ .lf-step-nav__prev }
</nav>
