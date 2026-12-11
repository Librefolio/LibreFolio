# 🔑 Ottenere e impostare la chiave CoinGecko

[CoinGecko](../assets/providers/coingecko.md) fornisce i prezzi delle tue criptovalute e può compilare il suo
[profilo](../assets/providers/coingecko.md#profile). Serve una chiave API: una gratuita è sufficiente. Questa
pagina ti porta dalla creazione dell'account al primo prezzo, in cinque passaggi. Per impostare la chiave serve un **amministratore** del tuo
LibreFolio.

## 💶 Quanto costa {: #cost }

Niente. Un account CoinGecko è gratuito e non richiede **alcuna carta di credito**. Il suo piano **Demo** consente 10.000 chiamate al mese e
100 al minuto ([piani di CoinGecko](https://www.coingecko.com/en/api/pricing)). Con un portafoglio tipico e le impostazioni
predefinite, LibreFolio utilizza circa 2.700 al mese per i prezzi, più 4–5 per ogni moneta di cui legge il profilo: vedi
[Crediti](../assets/providers/coingecko.md#credits).

## 1️⃣ Creare l'account {: #account }

1. Apri i [piani API di CoinGecko](https://www.coingecko.com/en/api/pricing).
2. Alla voce **Demo**, scegli **Start for Free** e registrati.

La guida ufficiale di CoinGecko, [Configurare la chiave API](https://docs.coingecko.com/docs/setting-up-your-api-key), ne mostra le
schermate passo dopo passo.

## 2️⃣ Creare la chiave {: #key }

1. Apri la [Dashboard per sviluppatori](https://www.coingecko.com/en/developers/dashboard) del tuo account.
2. Scegli **+ Add New Key**.
3. Copia la chiave. Tienila per te: è la password dell'API del tuo account CoinGecko.

## 3️⃣ Inserirla in LibreFolio {: #set }

Come amministratore:

1. Apri **Impostazioni › Plugin**.
2. In **Impostazioni condivise**, trova la scheda **CoinGecko**: è l'account CoinGecko usato da ogni plugin CoinGecko.
3. Incolla la chiave in **Chiave API**, lascia **Piano** su «Demo (gratuito)» e **Salva**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="plugin-group-coingecko" alt="La scheda CoinGecko in Impostazioni condivise, prima della chiave"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Il badge della scheda passa da **Da configurare** a **Configurato**, e la chiave risulta **Impostata**. La chiave è un
[segreto](plugins/secrets.md#secrets): una volta salvata, nessuno può rileggerla, nemmeno un amministratore. Per cambiarla, incollane una
nuova.

!!! tip "Sul server, invece"

    Chi gestisce il server può impostare la chiave nelle variabili d'ambiente, `LIBREFOLIO_PLUGIN_GROUP_COINGECKO_API_KEY` (e
    `LIBREFOLIO_PLUGIN_GROUP_COINGECKO_PLAN`, `demo` o `pro`). Il campo non può quindi essere modificato dalla pagina
    ([Impostato dal server](plugins/personal-and-instance.md#set-by-the-server)).

## 4️⃣ Fare una prova {: #try }

1. Apri **Asset** e crea un nuovo asset.
2. In **Cerca Online**, digita «bitcoin»: il chip CoinGecko ora è attivo e i suoi risultati sono tra gli altri.
3. Scegli **Bitcoin**. LibreFolio compila il nome, il tipo e la valuta, poi esegue **Testa Configurazione**:
   un prezzo e qualche giorno di cronologia indicano che la chiave funziona.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="coingecko-search" alt="Ricerca online con i risultati CoinGecko per bitcoin"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Quando crei l'asset, LibreFolio ne carica la cronologia: l'ultimo anno con il piano Demo
([perché](../assets/providers/coingecko.md#one-year)).

## 5️⃣ Tenere d'occhio i crediti {: #credits }

- La [Dashboard per sviluppatori](https://www.coingecko.com/en/developers/dashboard) di CoinGecko mostra quante chiamate ha usato la chiave
  questo mese.
- Anche LibreFolio le conta: il blocco **Chiamate** della scheda **CoinGecko** in **Impostazioni condivise**, in **Impostazioni ›
  Plugin**, mostra le chiamate di questa istanza relative a questo minuto, a questa ora, a questo giorno, a questa settimana e a questo mese, e un amministratore può impostare un limite
  per ciascuno (vedi [Chiamate e i loro limiti](plugins/calls.md)). Il mese di CoinGecko può ricominciare in un giorno diverso da
  quello di LibreFolio (il primo del mese, UTC): i due conteggi possono differire, e la Dashboard di CoinGecko riporta quello proprio dell'account.
- Sei a corto di crediti? Un amministratore può impostare un intervallo più lungo per **Aggiornamento del prezzo** (60, 120 o 240 minuti) sulla scheda CoinGecko
  in **Prezzi** dentro **Impostazioni › Plugin**: i prezzi si aggiornano meno spesso e i crediti durano di più.

## ⚠️ Da sapere {: #limits }

- **Un anno di cronologia** nel piano gratuito: carica i prezzi più vecchi con **Importa CSV** nell'[editor dati](../assets/detail/data-editor.md#import-from-csv) dell'asset.
- **Per le istanze self-hosted**: CoinGecko è pensato per istanze gestite da te; un servizio ospitato potrebbe disattivarlo.
  Chi lo attiva per un servizio a pagamento o ospitato è responsabile del rispetto dei termini di CoinGecko
  ([dettagli](../assets/providers/coingecko.md#self-hosted)).
- **I dati sono di CoinGecko**, secondo i [suoi termini API](https://www.coingecko.com/en/api_terms): chi crea la chiave
  li accetta. LibreFolio riporta la dicitura «Powered by CoinGecko» a favore di CoinGecko, come richiesto dai termini
  ([dove](../assets/providers/coingecko.md#attribution)).
- **Una chiave per l'intera istanza**: gli asset, i prezzi e il profilo CoinGecko di ogni utente consumano i crediti dello stesso account.

## 🔗 Correlati

- 🦎 **[CoinGecko](../assets/providers/coingecko.md)** — Cosa offre il provider, l'anno di cronologia, i crediti
- 🧩 **[Impostazioni dei plugin](plugins/index.md)** — Segreti, impostazioni impostate dal server, «da configurare»
