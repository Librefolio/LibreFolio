# 💱 3. FX (solo quando necessario)

Questo passaggio compare solo quando lo scenario necessita di tassi di cambio: quando una parte della liquidità o un prezzo è in una valuta diversa
da quella di valutazione.

## 💱 Tassi e spread

Il passaggio contiene un tasso $x$ per ogni coppia FX in gioco, ciascuno **Auto** o **Manuale**:

- **Auto**: l'ultimo tasso valido memorizzato in LibreFolio, letto all'apertura del passaggio e di nuovo subito prima del
  calcolo. Nessun provider di dati viene chiamato.
- **Manuale**: il tuo tasso.

Contiene inoltre uno **spread di conversione** $s$: una percentuale di ogni importo convertito, trattenuta come margine per una variazione
del tasso o per le commissioni del broker. Convertire un importo $D$ al tasso $x$ dà $D \cdot x\,(1 - s)$.

La valutazione, che confronta e somma gli importi nella valuta di valutazione, usa il tasso $x$ senza lo spread.

!!! example "Una conversione con uno spread dello 0,5 %"

    Converti 1.000,00 EUR in USD a un tasso di 1,10. Senza spread otterresti 1.100,00 USD; con
    $s = 0.5\%$ il piano conta 1.094,50 USD.

Quando LibreFolio non ha un tasso per una coppia, il passaggio propone **Aggiungi la coppia** o **Scarica i tassi**. Ciascuna di esse apre la
finestra corrispondente della pagina FX; nulla viene aggiunto o scaricato finché non confermi in quella finestra.

??? info "Un tasso memorizzato che il pianificatore non può usare"

    Un tasso memorizzato pari a 0, o infinito, viene ignorato a favore del tasso valido precedente. Un avviso indica la coppia, il giorno
    saltato e il giorno usato. Correggi quel giorno in **Modifica tassi** della coppia: fino ad allora i risultati possono essere leggermente
    approssimativi.

## ⚖️ Tassi coerenti tra loro

Nessuna conversione può creare valore. Con liquidità in CHF, un asset in USD e la valutazione in EUR, un CHF convertito in USD,
dopo lo spread, non può valere in EUR più di un CHF:

$$
x_{\text{CHF} \to \text{USD}}\,(1 - s)\,x_{\text{USD} \to \text{EUR}}
\le x_{\text{CHF} \to \text{EUR}}
$$

Lo stesso vale per ogni conversione tra due valute diverse da quella di valutazione. Altrimenti il risultato
è **Input non valido** ([Leggere il risultato](result.md)).

- La causa può essere un tasso **Manuale**, oppure tassi **Auto** provenienti da giorni o fonti differenti.
- Per risolverlo, allinea i tassi oppure imposta uno **spread di conversione** che copra la differenza.

??? info "Una piccola differenza è tollerata"

    Una differenza abbastanza piccola da derivare dalla memorizzazione dei tassi con dieci decimali è tollerata. La conversione usa allora,
    quando è più basso, il tasso ottenuto passando per la valuta di valutazione:

    $$
    \min\left(x_{\text{CHF} \to \text{USD}}\,(1 - s),\;
    \frac{x_{\text{CHF} \to \text{EUR}}}{x_{\text{USD} \to \text{EUR}}}\right)
    $$

    I tuoi tassi non vengono modificati: ogni conversione del piano mostra il tasso da cui parte come *spot* e il tasso che
    usa come *effettivo*.

## 🪙 L'arrotondamento è sempre a sfavore del piano

Ogni importo che il piano registra viene arrotondato una sola volta, all'unità minima della valuta (il centesimo per EUR o USD):

- gli importi che riceve, come quello che una conversione eroga, sono arrotondati **per difetto**;
- gli importi che paga, come un ordine e la sua commissione, sono arrotondati **per eccesso**.

Così l'arrotondamento non migliora mai un piano, e suddividere una conversione in conversioni più piccole non produce alcun guadagno. La colonna
**Arrotondamento** di **Saldi per broker e valuta** mostra quanto di ogni riga deriva dall'arrotondamento; ≈ contrassegna una cifra visualizzata
arrotondata.

??? info "Non supportato"

    Un tasso o uno spread diverso per broker, un margine di sicurezza sul tasso, una commissione di conversione in aggiunta allo spread e
    conversioni in più di un passaggio (per esempio EUR → USD → CHF).

---

<nav class="lf-step-nav" markdown>
[← 2. Route e obiettivi](routing-targets.md){ .lf-step-nav__prev }
[4. Strategia e calcolo →](strategy.md){ .lf-step-nav__next }
</nav>
