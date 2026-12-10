# ➕ Aggiungere una coppia di valute

Una coppia indica a LibreFolio da dove proviene il tasso di cambio tra due valute: un provider di banca centrale,
una catena di provider oppure tassi inseriti manualmente.

Clicca su **Aggiungi coppia** nella [pagina FX](index.md). La stessa finestra si apre dalla dashboard, dalla pagina di un asset e dal passaggio FX dell'allocatore PAC.

---

## 🧭 Aggiungere una coppia passo dopo passo

### 💱 Passaggio 1: scegli le due valute

In **Aggiungi nuova coppia di valute**, scegli la **Valuta base** e la **Valuta di quotazione**. Ogni elenco
nasconde le valute già abbinate all'altra valuta, quindi una coppia non può essere aggiunta due volte.

### 🛤️ Passaggio 2: scegli un percorso

Clicca su **Aggiungi percorso di conversione** per vedere tutti i modi in cui i provider possono produrre questo tasso di cambio:

- 🔗 **Conversione diretta (1 passaggio)** — un provider pubblica la coppia;
- 🔀 **Conversione a catena** — passa attraverso altre valute, con i percorsi raggruppati per numero di passaggi; un gruppo numeroso mostra i suoi primi 200 percorsi e un pulsante **Mostra altro** per gli altri. La finestra offre i percorsi più brevi e quelli della lunghezza successiva: con un percorso diretto, le catene di 2 passaggi; quando le catene più brevi sono di 2 passaggi, quelle di 3; e così via, fino a 4 passaggi. Ogni passaggio aggiuntivo è una conversione in più e una fonte in più che deve pubblicare nello stesso giorno;
- 🚫 **Non utilizzabile** — provider che non riescono a raggiungere questa coppia.

Filtra con la casella di ricerca (provider, valuta o paese), poi clicca su un percorso per aggiungerlo.

<div class="lf-screenshot-carousel" data-carousel="carousel-fx-routes" data-carousel-interval="6000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="fx" data-name="add-pair-routes" data-title="🔗 Percorsi diretti" alt="Aggiungi coppia — Percorsi diretti">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="fx" data-name="add-pair-chain" data-title="🔀 Percorsi a catena (multi-hop)" alt="Aggiungi coppia — Percorsi a catena">
</div>

??? tip "🛟 Percorsi di riserva — quando ne aggiungi più di uno"

    LibreFolio usa prima il percorso **#1** e prova il **#2** se fallisce durante una sincronizzazione, e così via. Trascina
    i percorsi per riordinarli; 🗑️ ne rimuove uno e ⚠️ mostra una nota del relativo provider.

??? note "🔀 Crea anche coppie intermedie — quando scegli un percorso a catena"

    Seleziona **Crea anche coppie intermedie** per salvare ogni passaggio come coppia a sé stante. Puoi poi
    sincronizzare ogni passaggio separatamente e convertire anche nella valuta intermedia: una catena memorizza solo
    il tasso di cambio della propria coppia.

??? note "✏️ Nessun percorso — solo tassi manuali"

    Puoi salvare senza un percorso, poi inserire manualmente i tassi
    nell'[editor dati](detail/data-editor.md) della coppia.

### 💾 Passaggio 3: salva

Clicca su **Salva configurazione**; la finestra si chiude subito.

- **Con un provider**, LibreFolio scarica l'**intera cronologia** della coppia fino a oggi, qualunque
  periodo mostri la pagina, comprese le coppie intermedie. Un messaggio riporta il risultato, in verde solo
  se tutto ha funzionato.
- **Senza un provider**, un messaggio conferma che la coppia è stata creata.

Clicca sul nome della coppia nel messaggio per aprirne la pagina.

---

## 🛤️ Percorsi diretti e a catena

Un **percorso diretto** usa un solo provider che pubblica entrambe le valute, come la BCE per
EUR 🇪🇺 / USD 🇺🇸. Quando nessun provider pubblica la coppia, un **percorso a catena** moltiplica i tassi di cambio dei
suoi passaggi. Una coppia X / Y, ad esempio, può passare X → EUR → Y, con ogni passaggio fornito da un provider che lo pubblica:

$$
r_{X\to Y} = r_{X\to\text{EUR}} \times r_{\text{EUR}\to Y}
$$

- Una catena ha un tasso di cambio solo nei giorni in cui **ogni passaggio** ne ha uno.
- Se un passaggio fallisce durante una sincronizzazione, l'intera catena fallisce: le catene più corte sono più affidabili.
- Il tasso di cambio di una catena può differire leggermente da una quotazione diretta di mercato.

---

## 🔗 Correlati

- 🔄 **[Sincronizzazione](sync.md)** — Scarica di nuovo i tassi in seguito
- 🔌 **[Configurazione provider](detail/provider.md)** — Modifica i percorsi di una coppia dopo averla creata
- 🧑‍💻 Per gli sviluppatori: **[Configurazione e routing FX](../../developer/backend/fx/configuration/index.md)** e **[Algoritmo della catena FX](../../developer/frontend/fx-chain-algorithm.md)**
