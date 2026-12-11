# ⚖️ Allinearsi con la banca {: #align-with-the-bank }

Dopo la **Revisione**, **Importa N transazioni** può aprire **Allinea con la banca**: confronta ciò che LibreFolio conterrà con ciò che dichiara la banca e propone ciò che chiude la differenza — un **Deposito** o un **Prelievo** che porta la cassa al saldo dell'estratto del conto, e una **Rettifica** per ogni posizione che i tuoi file provano.

LibreFolio registra un'operazione nel giorno in cui l'hai effettuata, mentre il saldo della banca cambia solo quando l'operazione viene pagata, qualche giorno lavorativo dopo. Perciò ogni confronto conta le operazioni importate già effettuate ma non ancora pagate in quel giorno, e entrambe le parti parlano della stessa cosa.

1. Le schede in alto mostrano ogni punto — il **Punto di partenza**, un punto **Dopo il buco** per ogni [buco](../danske-bank/align-with-the-bank.md#gaps), la [Verifica di fine periodo](../danske-bank/align-with-the-bank.md#end-of-period-check). Fai clic su una per vedere il suo confronto e solo le sue correzioni; fai di nuovo clic per vederle tutte.
2. Le correzioni, contrassegnate con `gap_fix`, sono **selezionate per impostazione predefinita**: togli la spunta a quelle che non vuoi (oppure usa **Seleziona tutto**, **Seleziona visibili**, **Deseleziona tutto**), poi fai clic su **Continua**.
3. Nell'editor, inserisci il **costo per azione** di ogni posizione contrassegnata come *costo da inserire* — il sito della banca mostra il prezzo medio di acquisto di ogni posizione. **Salva tutto** attende.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-gapfix-step" alt="Allinea con la banca: le schede Punto di partenza, Dopo il buco e Verifica di fine periodo sopra le correzioni proposte contrassegnate con gap_fix" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Il passo si apre **solo quando c'è qualcosa da mostrare** — di solito non dopo un'importazione annuale che si sovrappone alla precedente. Anche la cronologia inserita a mano conta: viene proposta solo la differenza. Se il confronto con la banca fallisce, puoi **Continuare** senza correzioni.
