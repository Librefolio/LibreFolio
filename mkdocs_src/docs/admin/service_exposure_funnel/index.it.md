# 🌍 Esporre in sicurezza: accesso pubblico con Funnel

LibreFolio su internet con Tailscale Funnel, a un indirizzo HTTPS pubblico, senza aprire porte sul router:

- la configurazione una tantum di **Funnel e ACL** nella console di Tailscale;
- il **Livello 3**: un indirizzo per LibreFolio, con un comando sul server;
- il **[Livello 4](multi_funnel/index.md)**: un indirizzo per servizio, ciascuno con il proprio container Docker.

Tailscale deve essere già installato sul server: il perché di Tailscale, il **Passaggio 0** (l'installazione) e i Livelli 1 e 2 privati sono in [Esporre in sicurezza](../service_exposure.md).
`6040` è la porta predefinita di LibreFolio: se nel tuo `.env` imposti una `PORT` diversa, usa quel numero.

---

## 🔑 Abilitare Funnel e ACL nella console {: #enabling-funnel-and-acls-on-the-console }

**Una tantum, necessaria per i Livelli 3 e 4.** Consente Funnel nelle regole di controllo degli accessi (ACL) di tutta la tailnet.

!!! warning "🔐 Prima di rendere il servizio pubblico"

    Con Funnel, chiunque su internet può aprire la pagina di accesso di LibreFolio.

    - Crea prima il tuo account: finché non esiste, chiunque può registrarsi e il primo account registrato diventa amministratore.
    - Poi una nuova istanza fa entrare solo con link di invito (**Registrazione** è **Su invito** per impostazione predefinita): inviane uno a ogni persona.
    - Se **Registrazione** in **Impostazioni globali** è **Aperta**, passala a **Su invito**, o a **Chiusa** se nessun altro deve unirsi ([Chi può registrarsi](../settings/registration.md)).

**Dove: nella console di amministrazione di Tailscale, pagina [Controlli di accesso](https://login.tailscale.com/admin/acls).**

1. Fai clic su **Aggiungi attributo nodo**.
2. Compila il modulo:

    | Campo | Valore |
    |---|---|
    | **Destinazioni** | I nodi autorizzati a usare Funnel. **Suggeriamo `tag:external_access`** (lo assegnerai ai container del Livello 4) oppure `autogroup:member` (tutti i dispositivi del tuo account). |
    | **Attributi** | `funnel` |
    | **Nota** | Qualche parola sul motivo della regola. |
    | **Pool IP, App, Capacità, ecc.** | Lasciali vuoti o ai valori predefiniti. |

![Aggiungi attributo nodo](../../static/tailscale-guide/TailscaleNodeAttribute.png)

Risultato: i nodi indicati possono attivare Funnel. Questa regola non è una chiave di autenticazione: le chiavi di autenticazione (Livello 4) registrano solo un nuovo dispositivo o container nella tailnet.

??? example "📄 Visualizza la configurazione JSON completa delle ACL per abilitare Funnel"

    **Dove: nel file dei criteri della tailnet**, se preferisci modificarlo direttamente. Abilita Funnel per i tuoi dispositivi e per i container con tag `tag:external_access`:

    ```json
    {
      // Declaration of authorized tags
      "tagOwners": {
        "tag:external_access": ["autogroup:admin"]
      },

      // Standard access rules
      "acls": [
        // Allows all nodes in your private network to communicate
        {"action": "accept", "src": ["*"], "dst": ["*:*"]}
      ],

      "ssh": [
        {
          "action": "check",
          "src":    ["autogroup:member"],
          "dst":    ["autogroup:self"],
          "users":  ["autogroup:nonroot", "root"]
        }
      ],

      // Enabling Funnel on specific nodes or tags
      "nodeAttrs": [
        {
          "target": ["autogroup:member"],
          "attr":   ["funnel"]
        },
        {
          "target": ["tag:external_access"],
          "attr":   ["funnel"]
        }
      ]
    }
    ```

---

## 🥈 Livello 3: Indirizzo HTTPS pubblico con Tailscale Funnel {: #level-3-public-https-address-with-tailscale-funnel }

**Ideale per un indirizzo pubblico, senza VPN sul client.** Funnel pubblica LibreFolio a `https://<server-name>.your-tailnet.ts.net`, che chiunque apre **senza installare Tailscale**.
HTTPS è anche ciò che consente di [installare LibreFolio come app (PWA)](../../user/pwa.md) sul telefono.

**Prima di iniziare:** completa [Funnel e ACL nella console](#enabling-funnel-and-acls-on-the-console).

```mermaid
graph LR
    User["👤 User (No VPN)"] -->|HTTPS Request| Funnel["☁️ Tailscale Funnel Ingress<br>(Tailscale Public Server)"]
    Funnel -->|WireGuard Tunneling| Server["🖥️ Local Server (tailscaled)<br>(100.a.b.c)"]
    subgraph LAN ["Local LAN Network"]
        Server -->|Local forwarding| LibreFolio["📊 LibreFolio (Port 6040)"]
        Server -.->|"<font color='red'><b>Cannot expose</b></font>"| Other["🔌 Other Local Services (Different ports)"]
    end
    style LibreFolio fill:#d4edda,color:#1b1b1b,stroke:#28a745,stroke-width:2px;
    style Other fill:#f8d7da,color:#1b1b1b,stroke:#dc3545,stroke-width:2px;
    linkStyle 3 stroke:#dc3545,stroke-width:2px;
```

### ▶️ Passaggio 1: Avvia il Funnel sul server {: #step-1-start-the-funnel-on-the-server }

**Dove: sul server, in un terminale.** Pubblica la porta locale di LibreFolio:

```bash
tailscale funnel --bg 6040
```

Risultato: LibreFolio è servito a `https://<server-name>.your-tailnet.ts.net` sulla porta 443. `--bg` lo mantiene in esecuzione dopo la chiusura del terminale; `tailscale funnel reset` lo arresta.

- Nessuna chiave di autenticazione: il server si è già unito alla tailnet nel [Passaggio 0](../service_exposure.md).
- Nulla da configurare in LibreFolio: Funnel invia `X-Forwarded-Proto: https`, quindi con il valore predefinito `SESSION_COOKIE_SECURE=auto` il [cookie di sessione](../configuration/sessions.md#session-cookie-secure) è contrassegnato `Secure`. `never` serve solo per un proxy che dichiara HTTPS a un browser su HTTP non cifrato.

### ✅ Passaggio 2: Approva e attendi la propagazione {: #step-2-approve-and-wait-for-propagation }

La prima volta, il terminale avvisa che Funnel non è ancora consentito per questo nodo:

```text
Funnel is enabled, but the list of allowed nodes in the tailnet policy file does not include the one you are using.
To give access to this node you can edit the tailnet policy file, or visit:

         https://login.tailscale.com/f/funnel?node=xxxxxx
```

1. **Nel browser**: apri il link, accedi a Tailscale e approva Funnel per questo nodo.
2. **Nel terminale del server**: compare il tuo URL pubblico.
3. **Da una rete esterna**: attendi qualche minuto perché i record MagicDNS si propaghino, poi apri l'URL.

Per controllare il risultato: [Verifica della sicurezza della connessione](../connection_checks.md#checklist).

⚠️ **Limiti:** una macchina ha un solo nome pubblico, condiviso da ogni servizio che pubblica. Il Livello 4 dà a ciascun servizio il proprio.

---

## 🔗 Correlati {: #related }

- 📄 **[Esporre in sicurezza](../service_exposure.md)** — Perché non il semplice port forwarding?, Passaggio 0: installa Tailscale sui tuoi dispositivi, Livello 1: VPN privata punto-punto, …
- 🔗 **[Link utili](../service_exposure.md)** — La console Tailscale, le ACL e le guide ufficiali a Funnel e Docker
