# 🛠️ Configura da un asset {: #configure }

Non devi uscire da un asset per modificare le impostazioni del suo provider: **Configura** apre lo stesso
modulo di questa scheda, per quel singolo provider di prezzi, sopra la finestra di dialogo in cui ti trovi.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="plugin-configure-from-asset" alt="Il modulo delle impostazioni del plugin aperto con Configura sopra la finestra di dialogo dell'asset"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🧾 Nella finestra di dialogo dell'asset {: #asset-dialog }

1. Apri **+ Aggiungi asset**, oppure **Modifica** su un asset, ed espandi **Assegnazione provider**.
2. Scegli il provider. Quando dispone di impostazioni, **Configura** si trova accanto al suo :material-help-circle-outline: link di aiuto; su un telefono, solo l'icona :material-tune:.
3. Fai clic su **Configura**, modifica le impostazioni e **Salva**.

Quando il provider non può ancora funzionare, un triangolo di avviso giallo sostituisce l'icona degli slider sul pulsante **Configura**, con un
tooltip che avverte che è necessario configurarlo. Su un pannello di sola lettura il triangolo compare da solo, senza **Configura**. Dopo un
salvataggio il triangolo si aggiorna di conseguenza, e l'asset che stai modificando rimane com'era.

---

## 🔍 Nella ricerca online {: #search-online }

Quando un provider deve essere configurato prima di poter cercare, i risultati iniziano con una riga *… deve essere configurato prima
di poter cercare* che riporta il nome del provider, affiancata dal pulsante **Configura** del provider. Una volta salvate le impostazioni, la ricerca viene eseguita di nuovo: un
provider che non ha potuto cercare non viene mai confuso con uno che non ha trovato nulla.

---

## 🔗 Correlati {: #related }

- 🚦 **[Configurato o da configurare](status.md)** — Quando un plugin può funzionare
- 📡 **[Provider di prezzi](../../assets/providers/index.md)** — Quale provider fornisce quali prezzi
