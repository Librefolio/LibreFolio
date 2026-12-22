# 🖼️ Protezione dei frame {: #frame-protection }

Un altro sito potrebbe mostrare LibreFolio dentro un frame nascosto e farti fare clic al suo interno senza che tu te ne
accorga. Per questo solo le pagine di LibreFolio possono mostrarlo in un frame. Il browser rifiuta ogni altra pagina, a
meno che tu non ne elenchi l'indirizzo.

| Impostazione | Cosa fa | Predefinito |
| --- | --- | --- |
| `LIBREFOLIO_FRAME_PROTECTION` | Solo le pagine consentite possono mostrare LibreFolio in un frame. | `true` |
| `LIBREFOLIO_FRAME_ANCESTORS` | Gli indirizzi delle altre pagine consentite. | nessuno |

## 🏠 Mostrare LibreFolio in Home Assistant {: #frame-home-assistant }

1. **Nel file `.env` di LibreFolio**, aggiungi l'indirizzo di **Home Assistant**, non quello di LibreFolio:

    ```env
    LIBREFOLIO_FRAME_ANCESTORS=https://ha.example.org:8123
    ```

2. Riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`.

3. **In Home Assistant**, apri **Settings › Dashboards › Add dashboard**, scegli la dashboard di tipo pagina web e dalle
   l'indirizzo di **LibreFolio**, come `https://ha.example.org:6040`. Home Assistant lo spiega in
   [Dashboards](https://www.home-assistant.io/dashboards/dashboards/).

Se apri Home Assistant a un indirizzo pubblico e l'indirizzo di LibreFolio porta nella tua rete di casa, Chrome può
bloccare il frame: se chiede il permesso di raggiungere i dispositivi della rete locale, concedilo.

!!! warning "L'accesso funziona solo quando i due indirizzi sono dello stesso sito"

    - **Stesso schema**: entrambi `https` o entrambi `http`. Un Home Assistant in `https` non può in alcun modo mostrare
      un LibreFolio in `http`.
    - **Stesso nome, o stesso dominio**: un nome con due porte (`ha.example.org:8123` e `ha.example.org:6040`), oppure
      due nomi di un tuo dominio (`ha.example.org` e `folio.example.org`).

    Altrimenti il frame mostra la pagina di accesso e l'accesso non funziona: il browser tiene l'accesso di un sito
    fuori dal frame di un altro. Due nomi sotto un dominio condiviso, come `duckdns.org`, sono due siti diversi.

## ✍️ Scrivere l'elenco {: #frame-ancestors }

Uno o più indirizzi, separati da virgole, ognuno come `http://name`, `https://name`, con `:port` quando la porta non è
quella consueta:

```env
LIBREFOLIO_FRAME_ANCESTORS=https://ha.example.org:8123,http://dashboard.lan:3000
```

Dopo il nome e la porta non va nulla, nemmeno una `/`, e non sono ammessi i caratteri jolly `*`. Un nome contiene
lettere, cifre, `-` e `.`; scrivi un indirizzo IP come `192.168.1.10`, mai come indirizzo IPv6. Un valore non valido
arresta il server all'avvio, che indica di quale indirizzo si tratta.

Con un elenco, LibreFolio invia `Content-Security-Policy: frame-ancestors 'self' …` con i tuoi indirizzi, e nessun
`X-Frame-Options`, un header più vecchio che non può nominarli. Senza elenco invia entrambi gli header.

## 🔓 Disattivare la protezione {: #frame-protection-off }

`LIBREFOLIO_FRAME_PROTECTION=false` consente a **qualunque** pagina di mostrare LibreFolio in un frame, e in quel caso
l'elenco non ha effetto. Preferisci l'elenco: apre la porta solo alle tue pagine.

## 🩺 Cosa dicono i controlli {: #frame-protection-check }

È il controllo `platform.frame_protection` dei [controlli all'avvio](startup_checks.md#startup-checks), elencato anche in
**Impostazioni › Amministrazione › Sicurezza**:

| Protezione | Elenco | Il controllo |
| --- | --- | --- |
| Attiva | con o senza | Superato, tra i [controlli superati](../settings/security_tab.md#security-passed). |
| Spenta | nessuno | Un'informazione: qualunque sito può mostrare LibreFolio in un frame. |
| Spenta | con indirizzi | Un avviso: l'elenco non ha effetto. |

Le regole che [LibreFolio applica alle sue pagine](csp.md#csp) (`object-src`, `base-uri`, `form-action`) non dipendono da
queste impostazioni.
