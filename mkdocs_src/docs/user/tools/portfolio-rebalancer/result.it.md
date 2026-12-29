# 📊 4. Lettura del risultato {: #reading-the-result }

Un piano calcolato si apre con la stessa intestazione del PAC: i
[riquadri **Quanto è buono** e **Punteggio**](../pac-allocator/result.md), i badge degli esiti, il **Punteggio** con il
suo $\lambda$, la **Distanza in denaro** $D/F$, e i **Costi e commissioni** $C$ (con **Target prima di tutto**, la
distanza e i costi a parte), e le note. Gli esiti (**Piano disponibile** con
**Ottimo dimostrato** o **Ottimo locale**, **Nessuna operazione**,
**Infattibile con questi vincoli**, **Nessun piano entro i limiti**,
**Servono altri dati**, **Input non valido**, **Scenario non supportato**) hanno
lo stesso significato che hanno nel PAC: vedi
[Lettura del risultato](../pac-allocator/result.md) nell'allocatore PAC.

Quando non esiste alcun piano e il passo **Obiettivi** contiene dei limiti, l'avviso recita
**Nessuna soluzione con questi limiti** ed elenca ogni riga con un limite, il suo
minimo e il suo massimo, ciascuna con un collegamento al passo **Obiettivi**. Il pianificatore
non sceglie quale limite allentare.

## 🗂️ Come è strutturato un piano

1. **Cifre chiave**:
    - **Vale oggi**: l'intero portafoglio oggi, $F$: gli asset che detieni al
      loro prezzo di quotazione, più tutta la liquidità e i contributi scelti per il piano.
      Sotto, le due parti, **Asset** e **Cassa**.
    - **Varrà dopo**: l'intero portafoglio dopo il piano, gli asset e la
      liquidità rimasta. È il valore di oggi meno i costi e le commissioni.
    - **Costi e commissioni**: quanto ti costa il piano, $C$, con le sue parti sotto.
    - **Distanza massima dall'obiettivo**: quanto è lontana dal proprio obiettivo la riga più distante
      dopo il piano, in punti percentuali, con lo stesso valore prima del
      piano. Le voci degli asset e della liquidità contano, compresa **Tutta la cassa** con un
      obiettivo; la parte senza obiettivo non conta.
    - **Rimasto in cassa**: tutta la liquidità alla fine del piano, con, valuta per
      valuta, quanto c'era all'inizio e quanto rimane.
    - **Ordini**: quanti ordini il piano ti chiede di inserire, con quanti
      broker, trasferimenti e cambi valuta comporta.
2. **Allocazione per voce**: per ogni asset e ogni voce di liquidità, la sua
   **Quota oggi** e il suo **Valore oggi**, la sua **Quota obiettivo** e
   il suo **Valore ideale**, la sua **Quota finale** e il suo **Valore finale**, lo
   **Scarto dall'ideale** e il **Valore comprato**. Ogni quota è una quota dell'intero portafoglio oggi, liquidità inclusa. Le ultime due righe suddividono ciò che non ha
   obiettivo: **Cassa senza obiettivo** e **Costi e commissioni**. Quando una riga ha un
   limite, compaiono le colonne **Minimo** e **Massimo**.
    - Con un obiettivo, la riga
      [**Tutta la cassa**](routing-targets.md#targets) prende il posto di
      **Cassa senza obiettivo**.
    - Con soli limiti, è una riga in più che ripete **Cassa senza
      obiettivo**, da confrontare con i tuoi limiti. Non si aggiunge al 100 %.
3. **Piano operativo**: i passaggi da seguire, numerati. Prima i depositi,
   i trasferimenti e i cambi valuta, nell'ordine mostrato, poi gli acquisti,
   una tabella per broker (**Acquisti su** seguito dal nome del broker). Il
   dettaglio di un ordine funziona come nel PAC.

    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="tools" data-name="rebalancer-result-plan" alt="Il Piano operativo a passaggi numerati: un versamento sul Broker, poi la tabella Vendite su Interactive Brokers, con la vendita di 6 quote di Apple, con prezzo, plusvalenza e tassa, poi Acquisti su Interactive Brokers, con l'acquisto di 5 quote di Microsoft">
    </div>

4. **Esposizioni – oggi, dopo il piano, obiettivo**: come l'intero portafoglio,
   liquidità inclusa, si distribuisce per tipo di asset, settore e paese, oggi, dopo il
   piano e rispetto al tuo obiettivo. La liquidità è l'ultima riga di ogni grafico. I grafici non
   modificano il piano.
5. **Saldi per broker e valuta**: come si muove ciascun saldo di cassa, con
   **Trasferimenti in entrata** e **Trasferimenti in uscita** tra le colonne, e ciò che rimane.
6. **Prova e solver**: come nel PAC.

La modalità privacy nasconde le stesse cifre del PAC, e anche le quantità delle tue
posizioni.

---

## 🔗 Correlati

- ⚖️ **[Ribilanciatore di portafoglio](index.md)** — i passaggi del pianificatore e i suoi limiti
- 📊 **[Lettura del risultato nell'allocatore PAC](../pac-allocator/result.md)** — gli esiti e l'intestazione in dettaglio

<nav class="lf-step-nav" markdown>
[← 3. Strategia e calcolo](strategy.md){ .lf-step-nav__prev }
</nav>
