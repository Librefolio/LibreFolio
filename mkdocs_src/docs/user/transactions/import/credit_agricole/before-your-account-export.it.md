# 🕰️ Prima dell'estratto conto {: #before-your-account-export }

L'elenco dei tuoi titoli può risalire più indietro dell'elenco del conto: la banca fornisce circa due anni di movimenti del conto, mentre l'elenco dei titoli risale al giorno in cui è stato aperto il tuo dossier. LibreFolio importa anche quelle righe titoli più vecchie, così le tue posizioni e le tue cedole sono complete.

## 📥 Cosa ottieni

Una riga titoli con denaro in un periodo che nessun file del conto copre (un acquisto, una cedola, un rimborso, un'obbligazione a scadenza) viene importata **con la propria liquidità**, e la sua descrizione termina con **[senza estratto conto]**.

- Un **acquisto** riceve un **Deposito** dello stesso importo, nello stesso giorno, collocato prima dell'**Acquisto**.
- Un **rimborso** o un'**obbligazione a scadenza** riceve un **Prelievo** dello stesso importo, dopo la **Vendita**.
- Una **cedola** viene importata al netto, come la mostra il file, senza righe aggiuntive.

Un avviso informativo ti dice quante righe sono state importate in questo modo. Il saldo iniziale dell'esportazione del conto corregge poi il resto.

!!! example "Un acquisto prima dell'estratto conto"

    L'elenco dei tuoi titoli inizia il 10/03/2023 con l'acquisto di BTP Demo 2030 per 5.000,00 EUR. L'elenco del conto inizia il 01/01/2025. LibreFolio importa un **Deposito** di 5.000,00 EUR e un **Acquisto** di 5.000,00 EUR in data 10/03/2023: la liquidità non va mai sotto zero e la tua posizione esiste da quel giorno.

!!! warning "Quei Depositi e Prelievi non sono la tua liquidità reale"

    Servono solo a far quadrare ogni operazione. Stipendio, bollette e bonifici di quegli anni non sono nell'elenco, quindi la liquidità di quel periodo non è quella della tua banca.

## 📂 Solo il file dei titoli

Il file del conto è facoltativo. Con il solo file dei titoli, ogni riga con denaro viene importata in questo modo, e un avviso segnala che non è stata caricata alcuna esportazione del conto. Puoi aggiungere il file del conto in seguito: vedi [Una seconda importazione](#second-import).

## 🧮 Un saldo iniziale calcolato da LibreFolio {: #a-starting-balance-worked-out-for-you }

L'esportazione Excel riporta il tuo **Saldo Iniziale**; il CSV no. Quando un CSV inizia **prima** del primo saldo del tuo file Excel, LibreFolio calcola il saldo del giorno precedente all'inizio del CSV: il saldo dell'Excel, meno quanto hanno mosso le righe del conto comprese nel mezzo. Un avviso mostra la cifra e le due date, così puoi confrontarla con l'estratto conto della banca.

I giorni compresi tra i due che nessun file del conto copre (un fine settimana, un mese che non hai scaricato) contano come giorni senza movimenti. L'avviso li nomina. Se in quei giorni la banca ha mosso del denaro, la cifra è sbagliata: scarica il periodo mancante.

## 🔁 Una seconda importazione {: #second-import }

- **Le righe già importate con il conto** sono mostrate nella tabella di revisione ma mai selezionate: cadono in giorni che un'importazione precedente già contiene. Un avviso le conta.
- **Un file del conto più vecchio aggiunto in seguito** può coprire giorni le cui righe sono state importate senza conto. Un avviso dice quante e per quale periodo: elimina le transazioni di questo broker e importa di nuovo tutti i suoi file insieme.

??? info "Dati di una versione precedente"

    Se hai importato Crédit Agricole con una versione precedente e vuoi lo storico che precede l'esportazione del conto, elimina le transazioni Crédit Agricole di questo broker e importa di nuovo.

<nav class="lf-step-nav" markdown>
[← Esportare dalla banca](export-from-the-bank.md){ .lf-step-nav__prev }
[Carica il set →](index.md#upload-the-set){ .lf-step-nav__next }
</nav>
