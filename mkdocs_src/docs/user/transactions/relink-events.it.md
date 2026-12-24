# 🔁 Ricollega eventi {: #relink-events }

È possibile collegare un dividendo, un pagamento di interessi o una rettifica all'**evento** dell'asset: il dividendo
annunciato dal provider, uno split… **Ricollega eventi** trova le transazioni prive di evento e propone quello a cui collegarle.

Una transazione perde il proprio evento quando [la modifica della valuta di un asset](../assets/create-edit/edit.md#changing-the-currency)
lo elimina. Un dividendo registrato prima che il suo evento fosse scaricato non ne ha mai avuto uno.

---

## 🔗 Collega gli eventi

1. Nella pagina **Transazioni**, fai clic su **Ricollega eventi** nella barra degli strumenti sopra la tabella.
2. Leggi i tre gruppi (sotto): ogni riga abbina una transazione all'evento che potrebbe ricevere.
3. **Collega** una riga, **Scegli evento** quando ce ne sono diversi, oppure **Crea evento** quando non ce n'è alcuno.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="relink-events-modal" alt="La finestra Ricollega eventi con i suoi tre gruppi, Con un evento, Senza evento e Più eventi: ogni riga contiene la transazione, la sua data e il movimento, l'evento trovato e l'azione, Collega, Crea evento o Scegli evento" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

La finestra elenca i tuoi **dividendi, pagamenti di interessi e rettifiche** che hanno un asset e nessun evento, presso i broker
in cui hai almeno il ruolo di Editor, dal più recente al più vecchio. Nulla viene collegato finché non fai clic.

| Gruppo | Significato | Cosa puoi fare |
|-------|---------|-----------------|
| **Con un evento** | Esattamente un evento dello stesso asset, nello stesso giorno, del tipo corrispondente | **Collega** la riga, oppure **Collega tutte** |
| **Senza evento** | L'asset non ha alcun evento del genere in quel giorno | **Crea evento** (o **Crea tutti**): inserisci il suo valore; l'evento viene creato e la riga collegata |
| **Più eventi** | Più di un candidato | **Scegli evento**: scegline uno dall'elenco, poi **Collega** |

Un gruppo senza transazioni non viene mostrato. L'azione di ogni riga è disponibile anche nel menu che si apre con il clic destro sulla riga (su un
telefono, tienila premuta).

!!! example "Un dividendo del 12 marzo"

    Hai registrato un dividendo di 25,00 EUR il 12 marzo. L'asset ha un evento dividendo datato 12 marzo: la riga si trova in
    **Con un evento**, e **Collega** li unisce.

---

## ☑️ Agisci su più righe

- **Collega tutte** e **Crea tutti** agiscono sulle righe lasciate dai filtri del gruppo, e indicano quante sono.
- Per agire solo su alcune righe, selezionale nei primi due gruppi. La barra sopra le tabelle mostra **Collega** e
  **Crea evento**, ciascuno con il numero di righe su cui agisce.
- Le righe collegate escono dall'elenco. Le altre righe selezionate restano selezionate, quindi dopo **Collega** la barra offre ancora
  **Crea evento** per le restanti.

Quando scorri la finestra verso il basso, la barra si sposta in fondo; lì **Esc** cancella la selezione e lascia la finestra
aperta.

??? info "Quando un collegamento viene rifiutato"

    - **Collega tutte** collega le sue righe in un unico salvataggio: se una qualsiasi viene rifiutata, nessuna viene collegata.
    - Dopo **Crea evento**, una riga viene collegata solo quando per quel giorno esiste poi esattamente un evento corrispondente. Una riga che si ritrova
      con più eventi attende **Scegli evento**.
    - Se il collegamento viene rifiutato, gli eventi restano creati e le righe compaiono sotto **Con un evento**, pronte per
      **Collega**.

---

## 📅 L'evento deve essere nello stesso giorno

Un candidato viene proposto solo se è **nello stesso giorno** della transazione, per lo stesso asset e del tipo
corrispondente: un dividendo con un dividendo, un pagamento di interessi con un evento di interessi o di scadenza, una rettifica con una rettifica prezzo o
uno split.

!!! example "Un dividendo accreditato due giorni dopo"

    Il tuo broker ha accreditato il dividendo il **12 marzo**; l'evento è datato **10 marzo**. La riga si trova in **Senza
    evento**, con l'evento *da creare*. Per usare invece l'evento del 10 marzo, apri la transazione e sceglilo tu stesso
    in **Evento Collegato** ([Modulo transazione](form.md)).

---

## 🔗 Correlati

- 💸 **[Transazioni](index.md)** — l'elenco, i suoi filtri e le sue azioni
- ✏️ **[Modifica della valuta](../assets/create-edit/edit.md#changing-the-currency)** — cosa elimina gli eventi di un asset
