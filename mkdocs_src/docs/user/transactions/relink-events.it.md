# 🔁 Ricollegare gli eventi {: #relink-events }

Un dividendo, un pagamento di interessi o una rettifica possono essere collegati all'**evento** dell'asset (il dividendo annunciato dal provider, uno split…). Il collegamento si perde quando [cambiare la valuta di un asset](../assets/create-edit/edit.md#changing-the-currency) elimina gli eventi a cui puntava, e un dividendo che hai registrato prima che il suo evento fosse scaricato non ne ha mai avuto uno. **Ricollega eventi**, nella barra degli strumenti sopra la tabella, trova quelle transazioni e propone l'evento da collegare.

La finestra elenca i tuoi **dividendi, interessi e rettifiche** che hanno un asset e nessun evento, sui broker in cui hai almeno il ruolo di editor, dal più recente al più vecchio. Ogni riga mostra l'asset, la data, il tipo e ciò che è stato trovato:

| Cosa vedi | Significato | Cosa puoi fare |
|--------------|---------|-----------------|
| **Un evento quel giorno** | Esattamente un evento dello stesso asset, lo stesso giorno, del tipo corrispondente | **Collega** la riga |
| **Nessun evento quel giorno** | L'asset non ha un evento di quel tipo in quel giorno | Nulla qui: aggiungi l'evento, oppure collegane un altro nella transazione |
| **N eventi quel giorno** | Più di un candidato | Nulla qui: LibreFolio non tira mai a indovinare. Scegli quello giusto nella transazione |

**Collega ogni riga con un evento** collega in una volta tutte le righe del primo tipo, con un unico salvataggio: se una viene rifiutata, nessuna viene collegata. Nulla viene collegato finché non clicchi.

!!! info "L'evento deve avere la stessa data"

    Un candidato viene proposto solo se cade **lo stesso giorno** della transazione. Deve essere anche lo stesso asset e del tipo corrispondente: un dividendo con un dividendo, un pagamento di interessi con un evento di interessi, una rettifica con una rettifica prezzo o uno split.

    Per esempio, hai registrato un dividendo il **12 marzo**. Un evento dello stesso asset datato **12 marzo** viene proposto. Un evento datato **10 marzo** **non** viene proposto, anche se è l'unico nelle vicinanze: la riga mostra *Nessun evento quel giorno*.

    È ciò che accade quando il tuo broker ha accreditato il dividendo qualche giorno dopo l'evento. Apri la transazione e scegli tu stesso l'evento in **Evento collegato** ([Modulo transazione](form.md)).
