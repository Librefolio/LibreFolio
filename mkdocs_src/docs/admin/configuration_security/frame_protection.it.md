# 🖼️ Protezione dei frame {: #frame-protection }

Decide se una pagina a **un altro indirizzo** può mostrare LibreFolio in un frame. Un altro indirizzo è un altro nome
host, o lo stesso su un'altra porta: una dashboard di Home Assistant su `http://homeassistant.local:8123` che mostra
LibreFolio da `http://homeassistant.local:6040`.

| `LIBREFOLIO_FRAME_PROTECTION` | Effetto |
| --- | --- |
| `false`, il predefinito su un'installazione tua | Qualsiasi pagina può mostrare LibreFolio in un frame. |
| `true` | Solo le pagine di LibreFolio stesso possono mostrarlo in un frame; ovunque altro, il browser rifiuta di visualizzarlo. |

**Quando attivarla:** su un'installazione tua, lascia spento se una tua pagina mostra LibreFolio in un frame, come una
dashboard di Home Assistant: con l'interruttore attivo, il browser rifiuterebbe di mostrarlo lì. Se nessuna delle tue
pagine lo fa, attivala: nessun altro sito potrà mostrare LibreFolio dentro le proprie pagine.

1. **Nel file `.env`**, aggiungi:

    ```env
    LIBREFOLIO_FRAME_PROTECTION=true
    ```

2. Riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`.
   Ogni risposta porta ora `X-Frame-Options: SAMEORIGIN` e `Content-Security-Policy: frame-ancestors 'self'`, la
   stessa regola nell'header più vecchio e in quello più nuovo.

Con l'interruttore attivo:

- lo stesso `Content-Security-Policy` porta anche le tre regole che [LibreFolio applica alle sue pagine](csp.md#csp) in
  ogni profilo (`object-src 'none'`, `base-uri 'self'`, `form-action 'self'`): non dipendono da questo interruttore.
  Un PDF conserva solo `frame-ancestors 'self'`, così che il browser possa ancora mostrarlo;
- una risposta `304 Not Modified` riceve solo `X-Frame-Options`, così che il browser mantenga la policy della copia
  che già ha.

È il controllo `platform.frame_protection` dei [controlli all'avvio](startup_checks.md#startup-checks). Passa sempre, e il log non ne
dice nulla; **Impostazioni › Amministrazione › Sicurezza** lo elenca tra i
[controlli superati](../settings/security_tab.md#security-passed):

| Interruttore | La scheda dice |
| --- | --- |
| Attivo | *Solo le pagine di LibreFolio stesso possono mostrarlo in un frame.* |
| Spento, su un'installazione propria | *Pagine a un altro indirizzo, come le tue dashboard, possono mostrare LibreFolio in un frame: il valore predefinito di un'installazione propria.* |
