# 📋 Link degli account {: #account-links }

Ogni link monouso dell'istanza, e il suo stato: inviti, link di reimpostazione password, verifiche email, il link di configurazione del primo amministratore, il cambio email del proprietario di un'istanza gestita e i cambi di indirizzo richiesti dagli utenti dal loro Profilo. Il link in sé non compare mai qui: viene mostrato solo una volta, quando viene creato.

**Dove:** **Utenti**, sezione **Link degli account**, sotto gli account.

<div class="screenshot-container" style="max-width: 800px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="users" alt="La sezione Link degli account, sotto gli account"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 📖 Leggere la tabella {: #read-account-links }

| Colonna | Cosa mostra |
|---|---|
| **Tipo** | *Invito*, *Reimpostazione password*, *Verifica email*, *Configurazione amministratore* o *Cambio email* |
| **Per** | L'account su cui agisce il link; per un invito, l'indirizzo scritto al suo interno, oppure *Chiunque abbia il link*; un badge **Admin** quando l'invito crea un amministratore |
| **Creato da** | L'amministratore che lo ha creato; *—* quando lo ha richiesto LibreFolio o la persona (una verifica, una reimpostazione dalla pagina di accesso) |
| **Creato**, **Scade** | Data e ora |
| **Stato** | *Aperto*; *Usato*, con quando e da chi; *Scaduto*; *Revocato*, con quando |

I link aperti sono nella prima tabella. Quelli chiusi — usati, scaduti o revocati — sono in **Link chiusi**, piegati: fai clic per aprirli. Ogni tabella ordina, filtra, nasconde colonne e scorre gli elenchi lunghi, come ogni tabella dell'app.

---

## 🚫 Revocare un link {: #revoke-link }

1. Apri il menu (⋮) di un link aperto e scegli **Revoca**.
2. Conferma.

Il link smette subito di funzionare e un invito libera il suo posto.

- ✅ Revocabili qui: inviti, link di reimpostazione password, verifiche email e i cambi di indirizzo richiesti
  da un utente dal suo Profilo. Revocare l'ultimo di un cambio di indirizzo annulla la richiesta: l'account mantiene
  il suo indirizzo.
- 👑 Il link di configurazione dell'amministratore in attesa viene annullato dal suo account:
  [Annulla il suo link di configurazione](waiting.md#cancel-setup).
- 🗝️ Il cambio email del proprietario di un'istanza gestita segue l'indirizzo impostato dall'host: non viene revocato qui.
