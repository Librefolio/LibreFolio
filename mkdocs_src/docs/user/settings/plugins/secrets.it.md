# 🔐 Segreti {: #secrets }

Alcune impostazioni sono segreti, come una chiave API. Un segreto è di sola scrittura:

- **Digitalo, poi salva.** Ciò che hai digitato viene inviato una volta, poi rimosso dalla pagina: da quel momento
  l'impostazione mostra solo *Impostato il* con la data e l'ora in cui è stato salvato, mai il segreto stesso, nemmeno
  a te.
- Il campo è contrassegnato come nuova password, così il browser non lo compila con una delle tue password salvate.
- **Sostituisci** apre il campo per un nuovo valore; **Annulla** mantiene quello salvato.
- **Cancella** elimina il segreto quando clicchi **Salva** (*Sarà eliminato al salvataggio.*);
  **Annulla** lo mantiene.

Gli utenti che non sono amministratori vedono un segreto dell'intera istanza come *Impostato il …* (*Impostato* quando lo
[imposta il server](personal-and-instance.md#set-by-the-server)) oppure *Non impostato*, e nient'altro. LibreFolio conserva cifrato un segreto
salvato: vedi [Segreti salvati e la chiave dell'istanza](../../../admin/configuration_secrets/plugin_settings.md#plugin-secrets).

---

## 🔗 Voci correlate {: #related }

- 🚦 **[Quando un'impostazione ha un problema](status.md#problems)** — Un segreto salvato che la chiave dell'istanza non può leggere
- 🔑 **[Ottenere e impostare la chiave CoinGecko](../coingecko-key.md)** — Un esempio: la chiave di un account condiviso
