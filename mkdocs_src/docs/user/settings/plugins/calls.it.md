# 📊 Le chiamate e i loro limiti {: #calls }

Ogni plugin che chiama un servizio esterno ha un blocco **Chiamate** nel proprio modulo, dopo le sue impostazioni: quante chiamate
questo LibreFolio ha effettuato a quel servizio e quante ne può effettuare.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="plugin-group-coingecko"
         alt="La scheda dell'account CoinGecko vista da un amministratore: sotto la sua chiave API e il Piano, il blocco Chiamate con le caselle Minuto, Ora, Giorno, Settimana e Mese, ciascuna con 0 chiamate e un campo Nessun limite modificabile">
</div>

Ogni casella conta le chiamate della finestra corrente, accanto al proprio limite: *412 / 2.000*, oppure solo le chiamate e
*Nessun limite*.

---

## 🕛 Finestre di calendario, in UTC {: #windows }

Il giorno ricomincia alle 00:00 UTC, la settimana inizia di lunedì, il mese inizia il giorno 1: una finestra corrisponde a un giorno di calendario, non alle ultime 24 ore. I conteggi vengono letti all'apertura della pagina e dopo un salvataggio: ricarica la pagina per vedere quelli più recenti.

---

## ✏️ Impostare un limite {: #set-a-limit }

I limiti sono impostazioni dell'intera istanza: solo un amministratore li modifica. Gli altri utenti li vedono in sola lettura, con
*Solo un amministratore può cambiare i limiti.*

1. Digita un numero intero in una casella. Una casella vuota significa nessun limite; **0** blocca il plugin e nessuna chiamata
   parte finché un amministratore non modifica il valore.
2. Fai clic su **Salva** nel modulo.

!!! example "Un limite giornaliero"

    Imposti **Giorno** a *2.000*. Alla 2.000ª chiamata del giorno la casella diventa ambra, con *Limite giornaliero raggiunto: 2.000
    su 2.000. Riprende il 18 novembre alle 00:00 UTC.* Nessuna chiamata va a quel servizio fino a mezzanotte UTC; poi le chiamate
    ripartono da sole.

    Le righe del minuto e dell'ora indicano solo l'orario.

---

## 🔒 Limiti impostati altrove {: #limits-elsewhere }

- **Impostato dal server**: la casella mostra il proprio valore con un lucchetto e, sotto le caselle, *Mese — Impostato dal server*
  ([Impostato dal server](personal-and-instance.md#set-by-the-server)).
- **Una variabile del server con un valore non valido** blocca il plugin: il modulo lo segnala in cima, in rosso, e la casella indica
  *valore non valido*. La variabile richiede un numero intero maggiore o uguale a 0, oppure nulla: un amministratore la corregge sul
  server.
- **Un servizio ospitato** può impostare i limiti da sé: il blocco mostra allora solo i conteggi e *Limite dell'istanza raggiunto:
  riprende …* quando una finestra è piena.

---

## 🤝 Un account condiviso da più plugin {: #shared-account }

Le chiamate di ogni plugin che usa un account condiviso, come quello di CoinGecko, vengono conteggiate sull'account. Perciò il blocco
**Chiamate** si trova sulla scheda dell'account, sotto **Condivise**. Il modulo di ogni plugin indica *Le sue chiamate vengono conteggiate su CoinGecko: il contatore e i limiti si trovano lì.*, e **Apri** porta quella scheda in primo piano.

---

## 🔗 Correlati {: #related }

- 🔑 **[Ottenere e impostare la chiave CoinGecko](../coingecko-key.md)** — L'account condiviso e il suo piano
- 🛠️ **[Impostazioni dei plugin per gli amministratori](../../../admin/configuration_secrets/plugin_settings.md#plugin-settings)** — Le variabili che impostano i limiti
