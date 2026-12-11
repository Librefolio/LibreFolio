# ➕ Crea e modifica asset

Aggiungi uno strumento che possiedi o che segui, collegalo a un provider di prezzi e mantieni corretti i suoi dettagli.

<div class="lf-screenshot-carousel" data-carousel="carousel-assets-create" data-carousel-interval="6000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="assets" data-name="create-modal" data-title="➕ Modulo di creazione manuale" alt="Modale di creazione manuale">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="assets" data-name="create-wizard-modal" data-title="🧙 Modulo di creazione automatica dalla procedura guidata di importazione" alt="Crea asset dalla procedura guidata">
</div>

## 🚀 Creare un asset {: #asset-creation-flows }

=== "Dalla pagina Assets"

    1. Nella pagina **Assets**, clicca **+ Add Asset**.
    2. In **Search Online**, digita un nome, un ticker o un ISIN e scegli un risultato: LibreFolio compila il
       modulo, collega quel provider e [controlla i suoi dati](provider.md#provider-data-comparison). Nessun risultato?
       Compila il modulo tu stesso e segnala la ricerca con [**Let us know**](#let-us-know).
    3. Controlla i campi qui sotto, poi clicca **Create Asset**.

=== "Da un'importazione da broker"

    1. Nella sezione **Resolve Assets** della procedura guidata di importazione, scegli **Create new asset** nel
       selettore del titolo.
    2. Il modulo si apre con i codici e i nomi del report. Se il report non ha un nome, **Name**
       inizia con l'ISIN (o con il ticker).
    3. Clicca una delle **Suggestions** sotto **Search Online** per cercare il titolo, oppure compila
       il modulo tu stesso. Poi clicca **Create Asset**.

    Se il risultato che scegli ha lo stesso nome di uno dei tuoi asset, LibreFolio propone di usare quell'asset; **Use it and add the key** salva anche i codici del report su di esso.

Controlla questi campi prima di salvare:

- **Name**: obbligatorio e univoco; appare un avviso se un altro asset lo usa già.
- **Type**: vedi [Scegliere il tipo di asset](#choosing-the-asset-type).
- **Units per single price**: a quante unità si riferisce un prezzo, di solito 1, e 100 per la maggior parte
  delle obbligazioni. Scegliere un risultato di **Search Online** lo imposta, come imposta il nome: al suggerimento
  del provider, quando ne fornisce uno, con una nota sotto il campo che ne spiega il motivo
  ([Yahoo Finance](../providers/yahoo-finance.md) suggerisce 100 per una quotazione londinese espressa in pence, per
  esempio); altrimenti a 100 per un **Bond** e 1 per qualsiasi altro tipo. Lo fa anche in **Edit Asset**,
  sovrascrivendo il valore salvato, che cambia solo quando salvi. Digitare nel campo rimuove la
  nota. Scegliere manualmente il **Type** lascia il campo così com'è; per un **Bond**, un suggerimento ti ricorda
  che le obbligazioni sono di solito quotate per 100.
- **Currency**: la valuta in cui sono espressi i prezzi. Per un fondo quotato in euro è EUR,
  anche quando il fondo è denominato in un'altra valuta.

Dopo il salvataggio dalla pagina **Assets**, la conferma rimanda al nuovo asset. Se l'asset ha un
provider, la sua cronologia dei prezzi inizia a scaricarsi subito.

## 🔎 Risultati di Search Online {: #search-online-results }

**Search Online** interroga tutti i provider contemporaneamente e ordina i loro risultati man mano che arrivano:
prima le fonti **premium** (quelle garantite dalla tua istanza, come i dati con licenza), poi
quelle **community**, ciascun gruppo per priorità. Nessuno dei provider inclusi in LibreFolio è
premium, e tutti hanno la stessa priorità: i risultati appaiono man mano che i provider rispondono, a meno che il tuo
amministratore [modifichi l'ordine](../../../admin/configuration_accounts/providers.md#provider-order).

Quando la ricerca ha incluso una fonte premium, la lista ha due parti:

- **Premium**: i risultati delle fonti premium, oppure *No results from the premium sources.*
- **Non-premium sources (community) · N risultati**, chiusa. Aprendola, prima appare un avviso: queste
  sono fonti di terze parti, LibreFolio non garantisce i loro prezzi o dati, e sceglierne una
  vale solo per questo asset. La sezione viene richiusa la volta successiva in cui apri il modulo.

### 📨 Non lo trovi? Facci sapere {: #let-us-know }

Una volta terminata una ricerca, qualunque cosa abbia trovato, anche dopo un errore o un timeout, la lista offre
*Can't find it?* **Let us know** (tra le due parti, quando ce ne sono due), purché l'app
sappia dove inviare il report. Il report va a chi fornisce supporto per la tua istanza. Se la lista si è
chiusa, clicca nella casella di ricerca per farla riapparire; svuotare la casella dimentica la ricerca.

Dove porta il link dipende dall'indirizzo di supporto della tua istanza; il suo tooltip te lo indica:

| Indirizzo di supporto | Cosa fa **Let us know** |
|---|---|
| Un indirizzo email | Si apre la tua app di posta con oggetto e dettagli già compilati |
| Una pagina web | La pagina si apre in una nuova scheda con l'oggetto e i dettagli nel suo indirizzo, così un modulo di supporto può compilarsi da solo. I dettagli vengono anche copiati, pronti da incollare lì; un messaggio conferma la copia, oppure dice che è fallita |
| Nessuno (il valore predefinito), su un'istanza self-hosted | Una nuova issue GitHub si apre in una nuova scheda, già compilata. È **pubblica**: rileggila prima di inviarla |

Il link manca, anche con un indirizzo di supporto, quando l'app non è riuscita a leggere la configurazione della tua istanza;
ricaricare la pagina riprova.

I dettagli sono in inglese: il testo che hai cercato; ogni provider interrogato e il suo esito (quanti
risultati, *nessuna risposta*, o un errore, con il suo codice quando ne ha uno; mai il messaggio dell'errore); gli
identificatori già presenti nel modulo, e la valuta e il tipo del modulo, a meno che siano ancora i valori predefiniti di un
modulo nuovo e vuoto (la tua valuta di base e Stock); la tua versione di LibreFolio, il profilo dell'istanza e la lingua dell'app. Quando modifichi un asset, i dettagli includono quindi
gli identificatori propri dell'asset (ISIN, ticker…), la sua valuta e il suo tipo, così come il modulo li mostra.
Non includono mai chi sei, un indirizzo email, l'indirizzo della tua istanza o alcun dato del portafoglio. Sei tu a inviare
il report, dal tuo dispositivo: non passa mai attraverso il server
LibreFolio.

## 🗂️ Scegliere il tipo di asset {: #choosing-the-asset-type }

Il campo **Type** apre un menu ricercabile dei
[tipi di asset](../../../financial-theory/instruments/asset-types/index.md). **ETF** e
**Crowdfunding** sono famiglie: aprine una per vedere prima il suo membro generico (**ETF**, **Crowdfund**),
poi quelli specifici come **Equity ETF** o **Real estate crowdfunding**. Digita qualche lettera per
cercare a entrambi i livelli, per nome o codice (per esempio `etf_bond`).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="type-picker-open" alt="Menu dei tipi con la famiglia ETF espansa, ogni tipo di ETF specifico mostra la sua icona composita">
</div>

!!! note "Un asset con transazioni non può diventare un Index"

    **Index** serve per un benchmark che segui, non per uno che negozi: una transazione non può essere registrata
    su un Index. Un asset che ha già transazioni quindi non può essere cambiato in quel
    tipo, in questo modulo né nell'[editor per più asset](bulk-edit.md): il salvataggio viene rifiutato e ne viene spiegato il motivo. Un Index che ha già transazioni viene lasciato com'è.

**Search Online** di solito imposta un tipo generico come **ETF**. Se sai cosa detiene il fondo,
affinalo, per esempio a **Equity ETF**: il suo badge e la sua icona mostrano allora cosa detiene. Un successivo
[controllo rispetto ai dati del provider](provider.md#provider-data-comparison) mantiene la tua scelta.

## 🔌 Collegare un provider di prezzi

Collegare un provider, confrontarne i dati con il modulo, cambiarlo o rimuoverlo: [Collegare un provider di prezzi](provider.md#collegare-un-provider-di-prezzi).

## 🛠️ Modificare un asset {: #editing-an-asset }

Cambiare i dati di un asset o la sua valuta: [Modificare un asset](edit.md).

## 🏷️ Modificare gli identificatori {: #one-instrument-several-codes }

Un solo asset con tutti i suoi codici: [Modificare gli identificatori](edit.md#one-instrument-several-codes).

## 🗺️ Impostare descrizione, settori e paesi {: #set-sector-and-country-distributions }

La descrizione e le ripartizioni per settore e per paese: [Impostare descrizione, settori e paesi](profile-data.md).

### 📥 Importare una distribuzione da CSV {: #importing-a-distribution-csv }

Caricare una ripartizione da un file: [Importare una distribuzione da CSV](profile-data.md#importing-a-distribution-csv).

## 🧺 Modificare più asset insieme {: #bulk-edit }

Dare lo stesso tipo, stato o link a molti asset insieme: [Modificare più asset insieme](bulk-edit.md).

## 🧲 Unire asset duplicati

Riunire un asset doppio in quello che tieni: [Unire asset duplicati](edit.md#unire-asset-duplicati).

## 🔗 Correlati

- 📊 **[Pagina di dettaglio dell'asset](../detail/index.md)** — Visualizza e analizza i dati dell'asset
- 👤 **[Profile](../detail/profile/index.md)** — Il profilo dell'asset e i suoi arricchitori
- 🔌 **[Providers](../providers/index.md)** — Provider di prezzi disponibili
- 🧬 **[Asset Identity](../../../developer/frontend/components/features/asset-identity.md)** — Per gli sviluppatori: come funzionano identificatori, confronti con i provider e fusioni
