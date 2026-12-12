# 🔗 Link dell'istanza: supporto, termini di servizio, privacy {: #instance-links }

**I tre indirizzi sono pubblici**: chiunque possa raggiungere il server può leggerli su `/api/v1/system/instance`.


## `LIBREFOLIO_SUPPORT_URL` {: #librefolio-support-url }

Dove gli utenti dell'istanza chiedono aiuto: una pagina con `http://` o `https://`, oppure un indirizzo email come `mailto:help@example.org`.

**Predefinito**: _non impostato_.

Ad esempio per un asset che la ricerca non trova ([Segnalacelo](../../user/assets/create-edit/index.md#let-us-know), sotto i risultati della ricerca):

- **Un indirizzo email**: l'app di posta dell'utente apre un messaggio con i dettagli della ricerca.
- **Una pagina**: si apre in una nuova scheda e riceve la segnalazione nei parametri di query `title` e `body`, come una issue GitHub precompilata, così che un modulo di supporto possa compilarsi da solo. I dettagli vengono copiati anche, per incollarli lì.
- **Non impostato**: su un'installazione propria (il profilo `selfhosted`), si apre una nuova issue pubblica su GitHub di LibreFolio con i dettagli, perché l'utente la riveda prima di inviarla.

Qualsiasi altro valore viene ignorato, come se non fosse impostato, e il server lo registra nei log una volta ([Un valore inutilizzabile](#unusable-instance-link)). Anche una pagina il cui indirizzo contiene un nome utente o una password vale come non impostata.

## `LIBREFOLIO_TOS_URL` {: #librefolio-tos-url }

I termini di servizio dell'istanza: una pagina con `http://` o `https://`, collegata dal link **Termini di servizio** dell'avviso legale.

**Predefinito**: _non impostato_.

L'avviso legale che ogni utente vede (Impostazioni › Informazioni, pagina di benvenuto, sotto la scheda di ogni pagina di accesso, in fondo alla barra laterale) rimanda ai termini con il link **Termini di servizio**, aperto in una nuova scheda. Non impostato: nessun link, solo l'avviso. A differenza di `LIBREFOLIO_SUPPORT_URL`, nessun `mailto:`.

## `LIBREFOLIO_PRIVACY_URL` {: #librefolio-privacy-url }

L'informativa sulla privacy dell'istanza, collegata come **Informativa sulla privacy** accanto ai termini di servizio: stesse regole di `LIBREFOLIO_TOS_URL`.

**Predefinito**: _non impostato_.

## ⚠️ Un valore inutilizzabile {: #unusable-instance-link }

Un valore inutilizzabile in `LIBREFOLIO_TOS_URL` o `LIBREFOLIO_PRIVACY_URL`, un indirizzo che include un nome utente o una password, non arresta mai il server: quel link resta nascosto e l'avviso legale è mostrato senza di esso.

Nel log compare un errore, `Invalid instance link`, la prima volta che ciascun processo del server risponde a `/api/v1/system/instance` (l'app lo legge non appena si apre):

- `problem`: la variabile e il suo valore. Un valore con una `@` non viene mostrato: potrebbe contenere un nome utente o una password.
- `consequence`: ciò che costa finché non lo correggi, ad esempio `the terms of service link stays hidden until it is fixed: the legal notice shows without it`.

Anche una `LIBREFOLIO_SUPPORT_URL` inutilizzabile registra lo stesso errore, con il proprio `consequence`. Correggi il valore, poi riavvia.
