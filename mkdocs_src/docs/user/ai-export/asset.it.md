# 🧠 AI Export dell'asset

Esporta un asset, con il suo storico di mercato e, se lo detieni, la tua posizione, per chiedere a un'AI informazioni
sull'asset o sulla tua posizione in esso. Le opzioni e le modalità di incollaggio sono nella
[Panoramica dell'AI Export](index.md).

---

## 📍 Dove trovarlo

Nella pagina di dettaglio di un asset, seleziona **AI Export** nella barra degli strumenti della pagina. Si apre inizialmente su
**Analisi di mercato dell'asset**.

L'esportazione riguarda l'asset aperto nella pagina, nella valuta mostrata dalla pagina, con l'ultimo giorno
dell'intervallo di date della pagina come data di esportazione. La tua posizione considera i broker di cui possiedi una
quota superiore allo 0%, ciascuno per la **tua quota**, sia nelle posizioni sia nei lotti FIFO; i broker che sono
soltanto condivisi con te vengono esclusi. Il
pannello [Analisi dei lotti FIFO](../dashboard/positions.md#fifo-lots-analysis) dell'app mostra invece gli importi
complessivi di ciascun broker, quindi i suoi lotti e quelli dell'esportazione possono differire su un broker di cui sei comproprietario.

Se non possiedi alcun broker, le esportazioni che leggono la tua posizione si interrompono con un messaggio che lo indica;
**Solo storico di mercato (senza posizioni)** e **Analisi di mercato dell'asset** funzionano comunque.

---

## 📤 Dati dell'esportazione

| Scelta | Cosa ottieni |
| :--- | :--- |
| **Posizione e storico di mercato (completo)** | Le tue posizioni nell'asset (costo, valore, P&L, performance, lotti FIFO), un contesto di mercato compatto e drawdown |
| **Solo storico di mercato (senza posizioni)** | Prezzi, rendimenti, indicatori, stati, eventi e drawdown, senza le tue posizioni |

---

## 🎯 Analisi

| Analisi | Cosa fa l'AI |
| :--- | :--- |
| **Revisione della posizione** | Esamina il valore, il costo, il P&L, i broker e i lotti della tua posizione, con il contesto di mercato; richiede una posizione nell'asset |
| **Analisi di mercato dell'asset** | Analizza lo storico dei prezzi, i rendimenti, la tendenza, il momentum, la volatilità, il drawdown e gli eventi |

---

## 🔗 Correlati

- 🧠 **[Panoramica dell'AI Export](index.md)** — opzioni, incollaggio e privacy
- 🔍 **[Pagina di dettaglio dell'asset](../assets/detail/index.md)** — da dove inizia l'esportazione
