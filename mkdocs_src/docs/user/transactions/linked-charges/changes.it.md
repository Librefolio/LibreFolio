# ⚠️ Quando una modifica rompe un collegamento

Una spesa e la sua transazione condividono broker e asset, e solo alcuni tipi possono essere collegati
([cosa può essere collegato](index.md#what-fits)). Perciò cambiare il tipo, il broker o l'asset di una riga collegata
può rendere il collegamento non valido. Il workspace bulk quindi sposta il gruppo insieme oppure te lo chiede, tutto in una volta, in una
finestra.

Qualunque sia la finestra, nulla cambia prima di **Applica** nel modulo, e nulla viene salvato prima di **Salva tutto**.

---

## 🧭 Cosa succede {: #overview }

| Cosa cambi | Su | Risultato |
|---|---|---|
| Data, valuta, importo, nota | Qualsiasi riga | Il collegamento resta |
| Il tipo, verso un altro collegabile: Commissione ↔ Imposta, Acquisto ↔ Vendita… | Qualsiasi riga (una riga salvata offre solo questi) | Il collegamento resta |
| Broker o asset | Una nuova transazione le cui spese sono tutte nuove | [Il gruppo si sposta insieme](#group) |
| Broker o asset | Una nuova riga collegata a una salvata | [«Scollegare una transazione salvata?»](#unlink-saved) |
| Il tipo, verso uno che non può essere collegato | Una nuova riga | [«Il legame non può restare»](#cannot-stay) |
| Broker o asset | Una riga salvata | Non è possibile: una riga salvata mantiene il suo broker e il suo asset |

---

## 🧩 Il gruppo si sposta insieme {: #group }

Finché una transazione e le sue spese sono tutte righe nuove, condividono broker e asset. Se cambi l'uno o l'altro nel
modulo della transazione o di una delle sue spese, cambia anche ogni riga del gruppo. Ognuna mantiene la propria data.
Il modulo lo indica sotto il broker.

!!! example "Correggere l'asset di un nuovo acquisto"

    Aggiungi un nuovo Acquisto di *ACME* per 1.000,00 EUR con una nuova Commissione di 2,00 EUR. Ti accorgi che l'asset è *ACME B*, non
    *ACME*. Cambialo sull'Acquisto: anche la Commissione diventa *ACME B*.

Un Acquisto che diventa un **Deposito** o un **Prelievo**, che non hanno asset, toglie l'asset anche alle sue nuove
spese.

---

## 🔓 «Scollegare una transazione salvata?» {: #unlink-saved }

Si apre quando cambi il broker o l'asset di una riga **nuova** collegata a una **salvata**. Una riga salvata non può
seguire, quindi il collegamento si romperebbe.

- **Annulla** — torna il vecchio valore.
- **Scollega** — la modifica viene applicata; le righe salvate vengono scollegate e restano come sono.

La finestra indica anche come tenerle insieme: clona le righe salvate con i nuovi valori, poi elimina quelle
originali.

!!! example "Una nuova commissione sotto un acquisto salvato"

    Il tuo Acquisto salvato di *ACME* ha una nuova Commissione di 2,00 EUR che hai appena aggiunto. Cambi l'asset della Commissione in *BETA*. La finestra
    riporta il nome dell'Acquisto salvato: **Scollega** lascia l'Acquisto com'è e mantiene la Commissione su *BETA*, come riga a sé.

---

## 🚫 «Il legame non può restare» {: #cannot-stay }

Si apre quando una riga **nuova** assume un tipo che termina il collegamento:

- una spesa collegata diventa qualcosa di diverso da una Commissione o da un'Imposta, ad esempio un Deposito;
- una transazione con spese assume un tipo che non può averle, ad esempio una Rettifica;
- una nuova spesa riceve un asset mentre la sua transazione, un Deposito o un Prelievo, non ne ha.

Le opzioni:

- **Annulla** — torna il vecchio tipo o il vecchio asset.
- **Scollega** — la modifica viene applicata; le righe dall'altra parte restano come righe a sé, con il loro broker, asset e
  data.
- **Elimina…** — solo quando tutto dall'altra parte è nuovo. Il pulsante indica cosa elimina, ad esempio **Elimina
  l'acquisto** o **Elimina le spese (2)**.

---

## 🔁 Trasferimenti e scambi {: #pairs }

Una transazione con spese collegate non può diventare metà di un trasferimento o di uno scambio. **Promuovi coppia** e
i suggerimenti di unione restano disattivati per essa, e ne indicano il motivo. Scollega le sue spese, oppure
contrassegnale per l'eliminazione, e l'offerta torna.

---

## 🔗 Correlati

- 📎 **[Spese collegate](index.md)** — cosa può essere collegato a cosa
- 📋 **[Nell'elenco e nel workspace](list.md)** — scollega ed elimina dalla barra di selezione
- 🧰 **[Il workspace bulk](../bulk-workspace.md)** — bozze, controlli e **Salva tutto**
