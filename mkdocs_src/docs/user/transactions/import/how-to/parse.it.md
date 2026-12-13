# 🧠 Passaggio 3: Analizza

LibreFolio legge ciascun file, lo controlla e lo riepiloga in una tabella:

| Colonna | Cosa conta |
| :--- | :--- |
| 📊 | Transazioni lette |
| 🏦 | Titoli trovati |
| ✗ | Titoli non ancora abbinati ai tuoi asset — li abbini in **Revisione** |
| 🔴 | Problemi di convalida: righe che non è stato possibile trasformare in transazioni |
| 🔧 | Campi da compilare prima del salvataggio (in rosso quando uno blocca il salvataggio) |
| ⚠️ ℹ️ | Due numeri: gli avvisi (ambra) richiedono un controllo, ad esempio righe saltate; le note (blu) spiegano una scelta fatta dall'importatore, senza nulla da correggere |

I riquadri sotto la tabella contano ciò che verrà realmente importato; **Visualizza tutto**, oppure **Visualizza dettaglio** nel menu **⋮** di una riga, apre i dettagli, con gli avvisi e le note elencati separatamente.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-step3" alt="Procedura guidata, passaggio 3: Analisi" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **Avvisi e note**: **Continua** elenca prima gli avvisi, poi le note; leggili, quindi fai clic su **Continua comunque**. Un avviso sulle righe che l'importatore ha lasciato fuori, perché non le conosce o non riesce a leggerle, ha un link per aprire una issue su GitHub.
- **Elaborazione di un file non riuscita**: un banner ne indica il motivo. Correggi il suo plugin in **Seleziona file**, quindi analizza di nuovo. **Rianalizza tutto** è presente nell'analisi solo dopo che è stato letto almeno un file; se nessuno lo è stato, torna a **Seleziona file** e fai clic su **Analizza (N)**.

<nav class="lf-step-nav" markdown>
[← Passaggio 2: Seleziona file](select-files.md){ .lf-step-nav__prev }
[Passaggi che compaiono solo quando servono →](extra-steps.md){ .lf-step-nav__next }
</nav>
