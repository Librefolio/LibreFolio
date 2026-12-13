# 🧩 Passaggi che compaiono solo quando servono {: #only-when-needed }

A seconda di ciò che trova **Analizza**, fino a tre passaggi possono precedere **Revisione**, in questo ordine. Apri quello che la procedura guidata ti mostra:

??? abstract "🧬 Unifica asset — quando lo stesso titolo compare con più di un nome o codice"

    I tuoi file descrivono lo stesso titolo più di una volta — con due nomi o codici, o in due file.
    Unificalo qui, altrimenti si trasforma in due asset con le transazioni divise tra loro.

    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="brokers" data-name="import-wizard-assets-step" alt="Procedura guidata di importazione — passaggio Unifica asset con un gruppo proposto">
    </div>

    Ogni scheda è un titolo: un bordo **verde continuo** indica unificato, un bordo **ambra tratteggiato** indica da
    confermare, un bordo **grigio** indica che non c'è nulla da decidere.

    - **Conferma** o **Dividi** una proposta; unisci o separa le schede con **⋮** (**Unisci con…**,
      **Rimuovi dal gruppo**) oppure tramite trascinamento.
    - **Fai clic su un badge del codice** per renderlo il codice principale (⭐) — scegli quello su cui sono quotati i prezzi; gli
      altri restano come alternative.
    - **Rinomina** con la matita; un titolo già presente nella tua libreria (**in archivio**) mantiene il suo nome.
    - **Continua** attende finché non resta aperta alcuna proposta: **Conferma tutto (N)** le risolve in una volta, e
      **Ripristina raggruppamento automatico** ricomincia da capo.

??? warning "🔧 Correzioni — quando l'importatore ha registrato righe che non è riuscito a comprendere completamente"

    L'importatore ha registrato righe che non è riuscito a comprendere completamente — oggi, righe dai report di
    [Crédit Agricole](../credit_agricole/index.md) e [Danske Bank](../danske-bank/index.md).

    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="brokers" data-name="import-wizard-fix-step" alt="Procedura guidata di importazione — passaggio Correzioni con righe segnalate">
    </div>

    Le righe sono raggruppate per domanda. Dai una risposta a ciascuna:

    - **Correggila**: scegli il tipo e, dove applicabile, il titolo e la quantità, quindi
      **Applica correzione**. Una commissione o un'imposta può appartenere a **Nessuno strumento (addebito del broker)**.
    - **Dividila**: separa il prezzo dalle commissioni, dalle imposte o dagli interessi maturati indicati nella
      nota contrattuale. Ogni addebito diventa una **Commissione** o un'**Imposta** (gli interessi maturati sono una
      **Commissione**) [collegata all'operazione](../../form.md#linked-charges): nell'editor bulk resta sotto
      l'operazione, in un gruppo chiuso che si apre con il chip **N spese**
      ([Spese collegate nel workspace](../../bulk-workspace.md#bulk-linked-charges)), e resta collegata una volta
      salvata. Se deselezioni l'operazione in **Revisione**, o lì è deselezionata perché duplicata, le sue spese
      arrivano come righe a sé. Un'importazione non collega mai righe che hai salvato prima.
    - **Mantieni come registrata**: accetta ciò che ha letto l'importatore.

    **Riga N nel file** mostra la riga originale, e **Ripristina** annulla una risposta. **Continua** attende
    ogni risposta; **Mantieni le restanti N righe come lette** risponde a tutte quelle aperte.

??? note "🧹 Duplicati — quando lo stesso movimento è presente in due dei file che importi insieme"

    Lo stesso movimento è presente in due dei file che importi insieme, ad esempio un estratto conto annuale e uno trimestrale.
    Le corrispondenze con transazioni già salvate non aprono questo passaggio: **Revisione** le segnala.

    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="brokers" data-name="import-wizard-duplicates-step" alt="Procedura guidata di importazione — passaggio Duplicati con una coppia di righe da file diversi">
    </div>

    - **Priorità dei file**: trascina i file nell'ordine di cui ti fidi e fai clic su **Ricalcola per priorità**.
      Ogni gruppo mantiene la copia del file con priorità più alta — mai una già salvata o in attesa nel workspace bulk.
    - **Mantieni**: seleziona le copie da importare, riga per riga; **Ripristina valori predefiniti** ripristina la scelta automatica.
    - **Confronta** mostra le copie affiancate, con le differenze evidenziate.

    <div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
        <img class="gallery-img" data-category="brokers" data-name="import-nway-compare" alt="Finestra modale di confronto a N vie con le differenze per campo evidenziate">
    </div>

    I gruppi sono elencati sotto **Sovrapposizione totale** (copie identiche) e **Sovrapposizione parziale** (qualcosa
    differisce).

<nav class="lf-step-nav" markdown>
[← Passaggio 3: Analizza](parse.md){ .lf-step-nav__prev }
[Passaggio 4: Revisione →](review.md){ .lf-step-nav__next }
</nav>
