# ⏳ Prezzi aggiornati e riportati

Un prezzo o un tasso di cambio riportato da una data precedente è normale: i fine settimana, i giorni festivi e gli strumenti quotati sui propri calendari di mercato lasciano continuamente lacune. Questa pagina indica quando un valore riportato inizia a pesare su un risultato e quali prezzi memorizzati sono in realtà valori riportati.

---

## ⏳ La soglia di obsolescenza {: #staleness-threshold }

Un valore riportato diventa **obsoleto** quando è più vecchio di **sette giorni di calendario** rispetto alla data che sostituisce. Solo un valore obsoleto pesa sulla serie per asset di un'analisi: viene registrato come prezzo mantenuto o punto FX, e ne basta uno solo per `carried_forward`.

Un valore più recente non degrada nulla, ma non è invisibile. Un prezzo riportato produce comunque un rendimento del periodo pari a zero, e tale rendimento entra nel campione (vedi [Limitazioni](index.md#limitations)). La soglia decide cosa conta come imperfezione, non quante imperfezioni siano tollerabili.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-notice" alt="Il laboratorio di correlazione della pagina Asset con cinque asset selezionati: un avviso indica che alcuni risultati sono parziali perché, per un asset, RE Loan Roma, i prezzi sono più vecchi di 7 giorni, ed elenca le misure interessate — giorno negativo, mese negativo, drawdown per asset, rischio e rendimento per asset, KPI di rischio per asset" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Sette giorni di calendario sono l'unica soglia di obsolescenza del progetto. Il [laboratorio di correlazione](../../../../user/assets/correlation/index.md) della pagina Asset e il replay storico valutano l'età di un prezzo sulla base degli stessi sette giorni, e gli avvisi che segnalano prezzi o tassi di cambio obsoleti la citano, come fa l'avviso qui sopra per un asset.

---

## 🔁 Riporti memorizzati {: #stored-carries }

Non ogni prezzo riportato arriva sotto forma di lacuna. Alcune fonti forniscono una riga per ogni giorno di calendario, ripetendo l'ultima chiusura nei giorni in cui il loro mercato è chiuso: justETF, ad esempio, ripete la chiusura del venerdì il sabato e la domenica. Lette come quotazioni, quelle righe aggiungerebbero un rendimento pari a zero che nessun mercato ha prodotto.

Quindi un prezzo memorizzato è un **riporto**, non una quotazione, quando valgono entrambe queste condizioni:

- è datato di sabato o di domenica, oppure in un giorno feriale che è festivo in almeno una delle principali borse — l'unione dei calendari che QuantLib fornisce per TARGET, Borsa Italiana, Xetra, Euronext Paris, London Stock Exchange, Svizzera e NYSE;
- la sua chiusura, nella valuta propria dell'asset, è **esattamente** la chiusura della riga precedente, senza alcuna tolleranza.

Tre tipi di riga restano quotazioni:

- il primo prezzo di una serie, che non ha una riga precedente;
- un prezzo invariato in un normale giorno feriale, perché una giornata senza variazioni di un'obbligazione o di un fondo monetario è reale;
- un prezzo che si è mosso in un fine settimana o in un giorno festivo, come accade per un cripto-asset.

!!! example "Un fine settimana in una serie justETF"

    La fonte memorizza 100,00 il venerdì, 100,00 il sabato, 100,00 la domenica e 101,00 il lunedì. Sabato e
    domenica ripetono esattamente il venerdì, in un fine settimana: entrambi sono riporti. Il lunedì si è mosso, quindi è
    una quotazione, e il suo rendimento è +1,00% rispetto al venerdì.

L'unione delle borse è sicura perché la regola richiede anche la ripetizione esatta. Uno strumento che è stato negoziato mentre un'altra borsa era chiusa si è quasi sempre mosso, e un prezzo che si è mosso resta una quotazione. Nel peggiore dei casi, una giornata realmente senza variazioni in una data del genere viene letta come un riporto.

??? info "Quando manca la tabella dei giorni festivi"

    La tabella dei giorni festivi viene creata all'avvio del server. Se non è stato possibile crearla, si applicano
    solo i fine settimana finché un tentativo successivo non riesce.

### 🧾 Cosa cambia un riporto {: #what-a-carry-changes }

Un riporto è l'ultima quotazione genuina riportata, con la data di quella quotazione: in un normale fine settimana è vecchio di uno o due giorni, ben al di sotto della soglia di obsolescenza. La sua data non è una data di quotazione dell'asset, quindi:

- nessun candidato al [calendario condiviso](alignment.md#alignment-what-missing-data-actually-costs);
- nessun giorno di osservazione per la serie dei rendimenti di un portafoglio (vedi [Copertura](alignment.md#coverage));
- nulla alle quotazioni che decidono se un asset può partecipare a un'analisi di un insieme di asset — almeno 20 nel periodo, il numero minimo che le analisi statistiche accettano;
- nulla a un [replay storico](../historical-replay/index.md), che richiede che l'asset sia valorizzato a entrambi gli estremi della sua finestra.

Quando la quotazione di un altro asset fa comunque comparire la data su un calendario condiviso, l'asset viene valorizzato lì alla sua ultima quotazione genuina. Quel punto conta come riportato nella misura di freschezza di [Copertura](alignment.md#coverage).
