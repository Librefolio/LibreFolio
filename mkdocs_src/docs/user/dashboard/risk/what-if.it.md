# 🔮 E se…? {: #what-if }

Cosa farebbe una crisi passata, o uno shock che immagini, al portafoglio che detieni oggi — e cosa potrebbe esserci in futuro? Il blocco parte chiuso: fai clic sul suo titolo per aprirlo.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-whatif" alt="Il blocco E se…? aperto: il Replay storico: avviso Parziale, Aggiungi: Shock ipotetico e Simulazione, e il riquadro Replay storico dopo Esegui replay, con il preset Crisi finanziaria globale e il suo periodo, il riquadro dell'asset escluso, la frase totale e la tabella con Peso, Rendimento, Contributo, Impatto ed Effetto" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Strumenti mostrati**

- **Replay storico** — un periodo passato reale, applicato al tuo portafoglio così com'è oggi → [Replay storico](../../../financial-theory/technical-analysis/risk-metrics/historical-replay/index.md)
- **Shock ipotetico** — un calo o un rialzo che assumi per ciascuna classe di asset, settore o area geografica → [Shock ipotetico](../../../financial-theory/technical-analysis/risk-metrics/hypothetical-shock.md)
- **Simulazione** — una gamma di futuri possibili, costruita dalla tua storia → [Modalità di simulazione](../../../financial-theory/technical-analysis/risk-metrics/simulation-modes/index.md)

**Come leggerlo**

- **Aggiungi uno strumento** con i pulsanti **Aggiungi:**; la sua **×** lo chiude e ne elimina il risultato. Gli strumenti che lasci aperti tornano la volta successiva, in questo browser.
- **Replay storico**: scegli una crisi in **Preset**, o un tuo **Periodo**, poi **Esegui replay**. Le posizioni senza prezzi per quel periodo vengono escluse, e un pulsante può proporre un periodo in cui hanno tutte dei prezzi.
- **Shock ipotetico**: fai clic su uno scenario, come *Crollo azionario*, per eseguirlo; **Mostra lo shock per bucket** ti permette di modificarne le ipotesi.
- **Simulazione**: scegli una modalità — *Storia rimescolata* è consigliata — e un orizzonte, in giorni o come anni, mesi e giorni (`2y3m5d`), poi **Simula**. Leggi il cono come una gamma di possibilità, non come una previsione.

!!! note "La simulazione dipende dalla storia che legge"

    Non legge il periodo della pagina: per impostazione predefinita usa tutta la storia condivisa dalle tue posizioni, fino a oggi, e il risultato indica quali date e quante osservazioni. In **Giorni estratti da** puoi scegliere invece **Un periodo che scelgo io** — un tratto più calmo o più turbolento di quella storia condivisa, mai prima del suo inizio e mai dopo oggi: un inizio troppo anticipato viene spostato all'inizio della storia condivisa, e il risultato lo dice. Una posizione con meno storia dell'orizzonte resta fuori — il suo peso conta come liquidità, e il risultato la nomina — a meno che nessuna di esse raggiunga l'orizzonte: in tal caso partecipano tutte, e quando la loro storia condivisa è più breve dell'orizzonte una riga color ambra lo segnala — vedi [Quanta storia legge la simulazione](../../../financial-theory/technical-analysis/risk-metrics/simulation-modes/index.md#why-beta).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="whatif-simulation" alt="Il riquadro Simulazione di E se…?: l'avviso sul modello, le cinque modalità con Storia rimescolata consigliata, orizzonte, percorsi e seed, e dopo Simula i valori terminali, il cono e Cosa ha ipotizzato questa simulazione" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

*[⬅️ Torna alla scheda Rischio](index.md)*
