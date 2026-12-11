# 👥 Impostazioni personali e dell'intera istanza {: #personal-and-instance }

Accanto al suo nome, ogni impostazione dice di chi è:

| | **Personale** | **Intera istanza** |
|---|---|---|
| **Il suo valore** | Il tuo: ogni utente ha il suo | Uno per tutti su questo LibreFolio |
| **Chi la modifica** | Tu | Un amministratore |
| **Chi la vede** | Solo tu: nemmeno un amministratore | Tutti; gli utenti che non sono amministratori la vedono in sola lettura, con *Solo un amministratore può modificarla.* Di un segreto, vedono solo se è impostato |
| **Cosa cambia** | Ciò che LibreFolio fa solo per te: le tue ricerche e i controlli del provider nella finestra di dialogo dell'asset, come **Verifica configurazione** | Tutto ciò che fa il plugin, prezzi e tassi di cambio inclusi |

I prezzi, gli storici dei prezzi e i tassi di cambio sono condivisi da tutti, quindi non dipendono mai dalla scelta di un
singolo utente: per essi, un'impostazione personale assume sempre il valore predefinito del plugin.

!!! info "🛡️ Per gli amministratori"

    Qui modifichi le impostazioni dell'intera istanza, come tutti gli altri modificano le proprie personali. Un'impostazione
    dell'intera istanza può anche essere fornita, invece, dalla configurazione del server: vedi
    [Impostata dal server](#set-by-the-server) e [Impostazioni dei plugin](../../../admin/configuration_secrets/plugin_settings.md#plugin-settings)
    nel manuale degli amministratori per le variabili.

---

## 🔒 Impostata dal server {: #set-by-the-server }

Un amministratore può anche fornire un'impostazione dell'intera istanza tramite la configurazione del server, con una
variabile d'ambiente. Nessuno può allora modificarla qui, nemmeno un amministratore.

L'impostazione mostra il suo valore in sola lettura, un segreto solo come *Impostato*, con :material-lock-outline: *Impostata dal server*.
Gli amministratori vedono anche il nome della variabile, che segue *Impostata dalla variabile del server*.

Per modificare una tale impostazione, un amministratore cambia la variabile e riavvia LibreFolio: vedi
[Una variabile blocca l'impostazione](../../../admin/configuration_secrets/plugin_settings.md#plugin-variable-lock).

---

## 🔗 Correlati {: #related }

- 🔐 **[Segreti](secrets.md)** — Cosa vede un utente non amministratore di un segreto dell'intera istanza
- 🛠️ **[Impostazioni dei plugin per gli amministratori](../../../admin/configuration_secrets/plugin_settings.md#plugin-settings)** — Le variabili del server
