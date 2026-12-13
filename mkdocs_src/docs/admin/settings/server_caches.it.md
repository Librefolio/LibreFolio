# 🗄️ Cache del server {: #server-caches }

LibreFolio mantiene in memoria le risposte recenti dei provider e i risultati calcolati.

**Dove:** **Impostazioni globali › Memoria › Stato cache**, alla fine della categoria. Il pannello elenca ogni cache con **Dimensione / Max** e **TTL** (per quanto tempo viene conservata una voce). Fai clic sull'intestazione di una colonna per ordinare; **Aggiorna** aggiorna i numeri.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="cache-panel" alt="Il pannello Stato cache: ogni cache con la sua dimensione rispetto al massimo, la sua durata e un pulsante Svuota, sotto Aggiorna e Svuota tutto">
</div>

Il pannello mostra i suoi numeri anche con la scheda bloccata. Con la scheda sbloccata, **Svuota** svuota una cache e **Svuota tutto** svuota tutte le cache, per forzare dati aggiornati senza un riavvio. Anche un riavvio svuota ogni cache.

!!! warning "Svuotare una cache rallenta il recupero successivo"

    Entrambe le azioni chiedono prima conferma. Dopo uno svuotamento, la richiesta successiva per quei dati torna ai provider: aspettati un rallentamento simile a un riavvio del server finché le cache non si riempiono di nuovo.

??? note "🧵 Più worker — quando il server viene eseguito con `--workers`"

    Ogni processo worker ha le proprie cache. Il pannello mostra e svuota quelle del worker che ha risposto; riavvia il server per svuotarle tutte.
