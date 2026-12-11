# 📊 Le chiamate e i loro limiti {: #calls }

Ogni plugin che chiama un servizio esterno ha un blocco **Chiamate** nel suo modulo, dopo le sue impostazioni: quante chiamate
questo LibreFolio ha fatto a quel servizio e quante ne può fare. Ha cinque riquadri, **Minuto**, **Ora**, **Giorno**,
**Settimana** e **Mese**: cinque affiancati su uno schermo largo, tre e due dove la scheda è più stretta, uno per riga su
un telefono. Ognuno mostra le chiamate della finestra corrente e
il suo limite, *412 / 2.000*, oppure solo le chiamate e *Nessun limite*.

- **Finestre di calendario, in UTC**: il giorno ricomincia alle 00:00 UTC, la settimana inizia di lunedì e il mese inizia il giorno 1. I
  conteggi vengono letti all'apertura della pagina e dopo un salvataggio: ricarica la pagina per vederne di più recenti.
- **I limiti sono impostazioni dell'intera istanza.** Un amministratore digita un numero intero in un riquadro e clicca
  **Salva** nel modulo; un riquadro vuoto significa nessun limite. **0** ferma il plugin: nessuna chiamata parte finché un amministratore
  non lo cambia. Gli altri utenti vedono i limiti in sola lettura, con *Solo un amministratore può modificare i limiti.*
- **Una finestra piena** fa diventare ambra il riquadro corrispondente, e una riga dice quando riprende, ad esempio *Limite giornaliero raggiunto: 2.000 su
  2.000. Riprende il 18 novembre alle 00:00 UTC.* (per le finestre Minuto e Ora è indicato solo l'orario). Fino ad allora LibreFolio
  non effettua chiamate a quel servizio, e le chiamate ripartono da sole.
- **Un limite impostato dal server** mostra il suo valore con un lucchetto e, sotto i riquadri, *Mese — Impostato dal server*
  ([Impostata dal server](personal-and-instance.md#set-by-the-server)).
- **Una variabile di limite con un valore non valido** ferma il plugin: il modulo lo dice in cima, in rosso, e il riquadro dice
  *valore non valido*. La variabile richiede un numero intero maggiore o uguale a 0, o nulla: un amministratore la corregge sul server.
- **Un account condiviso da più plugin** (CoinGecko): le chiamate di ogni plugin che lo usa contano sull'account,
  quindi il blocco **Chiamate** è sulla scheda dell'account, sotto **Impostazioni condivise**. Il modulo di ogni plugin dice *Le sue chiamate contano
  su CoinGecko: il contatore e i limiti sono lì.*, e **Apri** porta quella scheda in vista.
- **Un servizio ospitato** può impostare i limiti da sé: il blocco mostra allora solo i conteggi, senza i limiti, e
  *Limite dell'istanza raggiunto: riprende …* quando una finestra è piena.
