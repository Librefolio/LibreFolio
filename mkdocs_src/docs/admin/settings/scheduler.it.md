# 🕐 Scheduler dei dati di mercato {: #market-data-scheduler }

Lo scheduler aggiorna da solo prezzi, tassi di cambio e profili degli asset, anche quando nessuno è connesso:

- 💰 **Aggiornamento del prezzo corrente** — ogni pochi minuti, l'ultimo prezzo di ogni asset attivo con un provider di prezzi.
- 📊 **Sincronizzazione dello storico** — nei giorni e agli orari che scegli, i prezzi giornalieri di quegli asset e i tassi di ogni coppia FX con un provider, per almeno l'**Orizzonte di lookback**, per colmare le lacune.

    Se l'ultimo prezzo o tasso salvato è più vecchio, risale fino a quel giorno, per un massimo di un anno; un asset senza alcun prezzo salvato riceve solo l'orizzonte: lo scheduler non scarica mai uno storico completo. Le coppie con soli tassi manuali vengono saltate.
- 🪪 **Lettura del profilo degli asset** — una volta alla settimana, per impostazione predefinita il sabato alle `03:00`, il [profilo](../../user/assets/detail/profile/index.md) di ogni asset attivo con almeno un arricchitore: descrizione, paesi, settori, costi, cedole… I profili cambiano raramente: una volta alla settimana basta. Una fonte che rifiuta per troppe richieste viene interrogata ancora una volta, dopo la sua pausa.

Server spento o in sospensione all'ora della sincronizzazione: la sincronizzazione persa viene eseguita appena il server torna attivo, senza attendere l'orario successivo. Un server spento per settimane colma l'intera lacuna. Anche una lettura del profilo persa negli ultimi sette giorni viene eseguita appena il server torna attivo.

---

## ⚙️ Configurare la pianificazione {: #configure-the-schedule }

**Dove:** **Impostazioni globali › Job di aggiornamento › Configurazione pianificazione › Configura…**, con la scheda sbloccata. La finestra di dialogo ha il proprio pulsante **Salva**.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
 <img class="gallery-img" data-category="settings" data-name="scheduler-config" alt="La finestra Configurazione pianificazione: l'orologio UTC del server, il fuso orario, l'intervallo di aggiornamento, gli orari e i giorni di sincronizzazione e l'orizzonte di lookback" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

| Campo | Predefinito | Cosa imposta |
|---|---|---|
| **Fuso orario** | `UTC` | Il fuso orario degli orari e dei giorni seguenti; accanto, l'orologio UTC del server. Prima del primo salvataggio della pianificazione, `LIBREFOLIO_DEFAULT_TIMEZONE` **nel file `.env`** decide, se impostata; dal primo salvataggio, il tuo valore ha la precedenza, anche quando è di nuovo `UTC` ([Variabili d'ambiente](../configuration_accounts/sign_ups.md#accounts)). |
| **Aggiorna ogni** | 10 minuti | Ogni quanto vengono aggiornati i prezzi correnti, da 1 a 1440 minuti. |
| **Orari di sincronizzazione** | `06:00`, `23:00` | Quando viene eseguita la sincronizzazione dello storico; **Aggiungi orario** aggiunge uno slot. |
| **Giorni di sincronizzazione** | Da lun a sab | I giorni della sincronizzazione dello storico. |
| **Orizzonte di lookback** | 14 giorni | Quanti giorni passati controlla almeno ogni sincronizzazione, da 1 a 365. Risale più indietro, fino a un anno, quando l'ultimo prezzo o tasso salvato è più vecchio. |
| **Orari di lettura** | `03:00` | In **Lettura del profilo degli asset**: quando viene eseguita la lettura settimanale del profilo; **Aggiungi orario** aggiunge uno slot. |
| **Giorni di lettura** | Sab | In **Lettura del profilo degli asset**: i giorni della lettura del profilo. |

Mantieni almeno un orario e un giorno, per la sincronizzazione dello storico e per la lettura del profilo. Una sincronizzazione dopo la chiusura dei mercati (ad esempio `22:00`) ottiene i dati più completi.

??? warning "🌍 Cambiare il fuso orario — i job si spostano nel tempo"

    Gli orari e i giorni mantengono i loro valori ma contano nel nuovo fuso orario: i job vengono eseguiti in un altro momento. Seguono anche l'ora legale del fuso orario: `06:00` in `Europe/Rome` viene eseguito alle 05:00 UTC in inverno e alle 04:00 UTC in estate.

---

## 📜 Leggere il log dello scheduler {: #read-the-scheduler-log }

**Dove:** **Impostazioni globali › Job di aggiornamento › Stato dello scheduler**. Solo gli amministratori leggono lo stato e il log.

La riga mostra l'ultimo aggiornamento del prezzo corrente, con un punto per il suo risultato.

Mentre è in attesa un nuovo tentativo, una riga aggiuntiva ne indica l'orario: **Non riuscito: prossimo tentativo alle …** dopo un aggiornamento che non è riuscito a completarsi, altrimenti **Elementi in pausa ritentati alle …** per i prezzi rinviati perché il loro provider era in pausa. Dopo più aggiornamenti di fila non riusciti, una riga rossa dice quanti: **3 giri falliti di fila**.
Fai clic sulla riga (o su **Dettagli…**): si apre il **Log di esecuzione dello scheduler**.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
 <img class="gallery-img" data-category="settings" data-name="scheduler-log" alt="Il Log di esecuzione dello scheduler: un'esecuzione di Sincronizzazione dello storico con alcuni elementi non riusciti e un'esecuzione di Prezzo corrente senza alcun successo, sotto i filtri per job, stato e periodo" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- Ogni voce è un'esecuzione: job (la lettura settimanale è **Lettura profilo**), orario, durata e quanti elementi sono riusciti. 🟢 **OK**: tutti, o nulla da fare; 🟡 **Parziale**: alcuni non sono riusciti, oppure sono stati rinviati perché il loro provider si è messo in pausa dopo troppe richieste; 🔴 **Errore**: nessuno è riuscito e nessuno è stato rinviato.
- Fai clic su una voce: ogni asset o coppia FX, il suo provider e i prezzi modificati (**Delta**). Passa il mouse su un errore per leggerlo per intero; fai doppio clic (pressione prolungata su un telefono) per copiarlo.
- Un elemento rinviato mostra un'icona di pausa e **Rinviato: provider in pausa**: passa il mouse sull'etichetta per leggere il messaggio del provider. La voce conta gli elementi rinviati con ⏸, accanto a ✓ e ✗ (ad esempio `3/5 ✓ · 1 ⏸ · 1 ✗`), e **Nuovo tentativo alle** nell'intestazione indica l'orario del nuovo tentativo. Un elemento rinviato il cui provider ha detto quanto aspettare indica anche il proprio orario, **Nuovo tentativo alle …**, accanto a **Rinviato**.
- Filtra per job, stato o periodo, dall'ultima ora agli ultimi 30 giorni. Vengono conservate solo le esecuzioni più recenti.
