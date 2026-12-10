# 💱 FX (solo quando serve)

Questo passo appare solo quando lo scenario necessita di tassi di cambio.
Contiene un tasso di cambio $x$ per ogni coppia di valute in gioco, ciascuno
**Auto** o **Manuale**:

- **Auto**: l'ultimo tasso valido memorizzato in LibreFolio, letto quando il passo si
  apre e di nuovo appena prima del calcolo. Nessun provider di dati viene
  chiamato. Un tasso memorizzato che il pianificatore non può usare (0 o infinito,
  che una versione precedente poteva salvare) si salta per il precedente valido,
  con un avviso che nomina la coppia, il giorno saltato e quello usato: quel giorno
  va corretto in **Modifica tassi** della coppia; fino ad allora i risultati
  potrebbero essere lievemente approssimati.
- **Manuale**: un tuo tasso di cambio.

Contiene anche uno **Spread di conversione** $s$: una percentuale di ogni
importo convertito, mantenuta come margine per una variazione del tasso
ufficiale o per le commissioni del broker. Convertire un importo $D$ al tasso
$x$ (unità ricevute per ogni unità convertita) dà

$$
D \cdot x\,(1 - s)
$$

invece di $D \cdot x$. La valutazione, che confronta e somma importi nella
valuta di valutazione, usa il tasso ufficiale $x$ senza spread; le conversioni
usano il tasso con lo spread, $x\,(1 - s)$.

I tassi devono anche essere coerenti tra loro, affinché nessuna conversione
crei valore: con liquidità in CHF, un asset in USD e valutazione in EUR, per
esempio, un CHF convertito in USD dopo lo spread non può valere più in EUR di
un CHF,

$$
x_{\text{CHF} \to \text{USD}}\,(1 - s)\,x_{\text{USD} \to \text{EUR}}
\le x_{\text{CHF} \to \text{EUR}}
$$

e lo stesso vale per ogni conversione che il piano può richiedere tra due
valute diverse dalla valuta di valutazione. Altrimenti il calcolo non parte e
l'esito è **Input non valido** (vedi
[Leggere il risultato](result.md)): la causa può essere un tasso
**Manuale** o tassi **Auto** da giorni o fonti diversi, quindi allinea i tassi
o imposta uno **Spread di conversione** che copra la differenza. È tollerato
solo uno scarto abbastanza piccolo da derivare dalla memorizzazione dei tassi
con dieci decimali: la conversione usa allora il tasso attraverso la valuta di
valutazione quando questo è inferiore,

$$
\min\left(x_{\text{CHF} \to \text{USD}}\,(1 - s),\;
\frac{x_{\text{CHF} \to \text{EUR}}}{x_{\text{USD} \to \text{EUR}}}\right)
$$

così non crea comunque valore. Quando i tassi concordano, questo tasso è il
solito $x\,(1 - s)$. I tuoi tassi non vengono modificati: ogni conversione del
piano mostra il tasso da cui parte come *spot* e il tasso che usa come
*effettivo*.

Ogni importo che il piano registra viene arrotondato una volta, sul suo valore
finale esatto, all'unità minima della valuta (il centesimo per EUR o USD), e
sempre a sfavore del piano: gli importi che riceve (ciò che una conversione
eroga) sono arrotondati per difetto, gli importi che paga (il costo di un
ordine e la sua commissione) sono arrotondati per eccesso. Così
l'arrotondamento non migliora mai un piano, suddividere una conversione in
conversioni più piccole non guadagna nulla, e la parte di arrotondamento di
**Non investito** non è mai negativa. La colonna **Arrotondamento** di
**Saldi per broker e valuta** mostra quanto di ogni riga deriva
dall'arrotondamento: ≈ contrassegna una cifra mostrata arrotondata, come quando
la differenza esatta non ha una forma decimale finita (per esempio dopo aver
convertito USD → EUR a $1/1.085$), e una differenza inferiore all'unità minima
mantiene le cifre necessarie, come ≈ −0,0022 anziché ≈ −0,00.

Quando LibreFolio non ha un tasso per una coppia, il passo offre **Aggiungi la
coppia** o **Scarica i tassi**: ciascuno apre la finestra corrispondente della
pagina FX, e nulla viene aggiunto o scaricato finché non confermi lì.

Non ancora supportato: un tasso di cambio o uno spread diverso per broker, un
margine di sicurezza sul tasso, una commissione di conversione oltre lo spread,
e conversioni in più di un passo (per esempio EUR → USD → CHF).
