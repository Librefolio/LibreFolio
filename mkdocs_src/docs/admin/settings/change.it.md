# ✏️ Modificare un'impostazione {: #change-a-setting }

Ogni impostazione della scheda si modifica allo stesso modo: sblocca la scheda, modifica, salva.

---

## 🔓 1. Sbloccare la scheda {: #1-unlock-the-tab }

**Dove:** **Impostazioni › Amministrazione › Impostazioni globali**. Il pannello raggruppa le impostazioni per categoria.
Fai clic sull'**icona del lucchetto** (🔒) nell'intestazione.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="global-settings" alt="Impostazioni globali, scheda bloccata: le categorie a sinistra, ogni impostazione con il suo valore, poi lo stato dello scheduler, la sua pianificazione e le cache del server" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 💾 2. Modificare e salvare {: #2-edit-and-save }

- Nulla viene scritto finché non fai clic su **Salva** accanto a un'impostazione o su **Salva tutto** nell'intestazione. **Annulla** e **Annulla tutto** ripristinano i valori salvati.
- **Ripristina predefinito** e **Ripristina tutti ai valori predefiniti** inseriscono i valori predefiniti, pronti da salvare.
- I valori salvati si applicano subito, senza riavvio.

??? note "🔒 Blocco con modifiche non salvate — quando una finestra di dialogo chiede prima conferma"

    Fai clic sul lucchetto con modifiche non salvate: chiede se scartarle. **Annulla** conserva le modifiche; **Scarta** ripristina i valori salvati e blocca la scheda.

??? tip "💻 Impostazioni mancanti — ricreale dalla riga di comando"

    Ogni avvio del server ricrea le impostazioni mancanti con il loro valore predefinito. Per farlo senza riavviare, **nel terminale del server**, con lo [strumento da riga di comando](../cli_tools/index.md):

    ```bash
    pipenv run ./dev.py user init-settings
    ```

    I valori che hai modificato vengono conservati.
