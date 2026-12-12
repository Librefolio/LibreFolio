# 🚦 Configurato o da configurare {: #configured }

Il badge accanto al nome di ogni plugin dice se può funzionare:

- **Configurato**: ogni impostazione obbligatoria ha un valore che LibreFolio può usare.
- **Da configurare**: un'impostazione obbligatoria non ha un valore utilizzabile — mai impostata, o un segreto che non può più
  essere letto — oppure una variabile del server che imposta una delle sue impostazioni non è valida.

LibreFolio non chiama un plugin **Da configurare**:

- i suoi prezzi o tassi di cambio non vengono aggiornati;
- una ricerca dice che deve essere configurato, con un pulsante [Configura](configure.md);
- **Verifica configurazione** fallisce con ❌ *Questo provider deve essere configurato prima dell'uso*.

Alcuni plugin forniti con LibreFolio non richiedono impostazioni e sono sempre **Configurati**, come **JustETF** e
**Borsa Italiana**. Altri restano **Da configurare** finché non viene impostata la loro chiave: **CoinGecko** (la chiave
API dell'account), **Banxico** (il token) e **BOK** (la chiave API).

---

## ⚠️ Quando un'impostazione ha un problema {: #problems }

| L'impostazione dice | Cos'è successo | Cosa fare |
|---|---|---|
| *La variabile del server … non è valida: il plugin resta non configurato finché non viene corretta.* | La variabile che la imposta contiene un valore che l'impostazione rifiuta, oppure indica un file che non può essere letto. LibreFolio non applica mai un fallback a un valore salvato né al valore predefinito. Gli amministratori vedono il nome della variabile | Un amministratore corregge la variabile e riavvia LibreFolio |
| *Il valore salvato non è più valido: si applica il valore predefinito.* | Il plugin non accetta più il valore salvato in precedenza, ad esempio dopo un aggiornamento | Scegli di nuovo un valore e salvalo, oppure lascialo così: nel frattempo si applica il valore predefinito |
| *Salvato, ma la chiave di questa istanza non può leggerlo. Se un amministratore può rimettere la vecchia chiave, è la prima cosa da fare; altrimenti inseriscilo di nuovo.* | Un segreto salvato non può più essere letto, perché la chiave di cifratura dell'istanza è cambiata. LibreFolio lo conserva, ma non lo usa mai | Se un amministratore può ancora rimettere la vecchia chiave dell'istanza, è la prima cosa da fare ([perché](../../../admin/configuration_secrets/instance_key.md#instance-key)). Altrimenti, digita di nuovo il segreto e salvalo; per un segreto dell'intera istanza, lo fa un amministratore |

---

## 🔗 Voci correlate {: #related }

- 🔐 **[Segreti](secrets.md)** — Una chiave digitata di nuovo dopo il cambio della chiave dell'istanza
- 🔒 **[Impostato dal server](personal-and-instance.md#set-by-the-server)** — Un'impostazione che un amministratore dà con una variabile
