# 🐳 Guida avanzata a Docker

Per chi personalizza il deployment Docker, compila la propria immagine o fa manutenzione sul container.
Per una prima installazione, parti dalla [Guida all'installazione](../../user/installation.md).

Due file Compose:

| File | Immagine che esegue |
| --- | --- |
| `docker-compose.prod.yml` | L'immagine ufficiale da GHCR. La guida all'installazione lo salva come `docker-compose.yml`. |
| `docker-compose.yml`, nel repository | Un'immagine compilata da te con `./dev.py docker build`. |

Dove si lanciano i comandi di queste pagine:

| Comando | Dove |
| --- | --- |
| `docker compose …` | Sull'host, nella cartella che contiene `docker-compose.yml` e `.env`. Non serve un checkout. |
| `./dev.py docker …` | Sull'host, nella radice di un checkout del repository. |
| `./dev.py docker exec <cmd>` | Dal checkout; il comando gira **dentro il container** in esecuzione ([dettagli](commands.md#docker-exec)). |
| `docker compose run --rm librefolio …` | Nella cartella di `docker-compose.yml`, con il server fermo: un container usa e getta ([correzioni](post_migration.md#post-migration-fixes)). |

---

## 📚 Le pagine di questa guida {: #pages }

- 📄 **[Il file Compose](compose.md)** — cosa imposta `docker-compose.yml`, quale valore prevale, la directory dei dati, come personalizzarlo, variabili d'ambiente
- 👤 **[Utente e permessi](permissions.md)** — chi possiede i file di `LibreFolio-data/`, e come far coincidere l'utente dell'host
- 🛠️ **[Comandi Docker](commands.md)** — compilare ed eseguire l'immagine, `docker exec`, modalità di test
- 📈 **[Monitorare LibreFolio](monitoring.md)** — il controllo `/api/v1/system/ready` per Uptime Kuma o un orchestratore
- 🩹 **[Correzioni post-migrazione](post_migration.md)** — le riparazioni a ogni avvio, e come eseguirle con il server fermo
- 💾 **[Backup del database](database_backup.md)** — una copia coerente del database, con o senza arresto
- ✅ **[Verificare l'immagine che scarichi](verify_image.md)** — controlla che un'immagine provenga dalla pipeline di LibreFolio

---

## ⚠️ Prerequisiti {: #prerequisites }

1. **Gruppo Docker (Linux)**, per usare Docker senza `sudo`. Sull'host:

    ```bash
    sudo usermod -aG docker $USER
    ```

    Poi esci e rientra, oppure esegui `newgrp docker`. Senza, ogni `docker` e `docker compose` fallisce con un errore di permessi.

2. **File `.env`**, accanto al file Compose. `./dev.py docker build` rifiuta di procedere senza. In un checkout:

    ```bash
    cp .env.example .env
    $EDITOR .env          # review and customize parameters
    ```

---

## 🏗️ Architettura {: #architecture }

L'immagine è **solo runtime**: applicazione web (SvelteKit) e documentazione (MkDocs) sono compilate sull'host e copiate dentro; `./dev.py docker build` lo fa per te.
Fasi di build, contenuto e avvio: [Panoramica dell'architettura → Immagine Docker](../../developer/architecture/overview/docker.md#docker-image).

---

## 🏭 Considerazioni sulla produzione {: #production-considerations }

Prima di usare LibreFolio sul serio: [personalizza il file Compose](compose.md#1-customizing-docker-composeyml), imposta le [variabili d'ambiente](compose.md#4-environment-variables), pianifica il [backup del database](database_backup.md) e [verifica l'immagine](verify_image.md). Poi esponilo:

### 🔒 Sicurezza ed esposizione (Tailscale e reverse proxy) {: #2-security-and-exposure-tailscale-and-reverse-proxy }

| Via | Quando | Guida |
| --- | --- | --- |
| <span class="lf-recommended"></span>**Tailscale** (consigliato, il più semplice) | HTTPS automatico, senza porte del router né DNS pubblico | [Guida all'esposizione con Tailscale](../service_exposure.md) |
| **Reverse proxy classico** (Nginx, Traefik) | Hai già un'infrastruttura web, certificati SSL/TLS tuoi, più applicazioni su un server, header di sicurezza o limitazione della frequenza personalizzati | Sotto |

Una volta esposto, [Verifica della sicurezza della connessione](../connection_checks.md) mostra come controllare che gli utenti si connettano in modo sicuro e, [dietro un reverse proxy](../connection_proxy/index.md#reverse-proxy), che il cookie di sessione sia `Secure`.

Dietro un reverse proxy classico, **in `.env`** indica anche di quale proxy fidarsi (`FORWARDED_ALLOW_IPS`) o quale header contiene l'indirizzo del visitatore (`LIBREFOLIO_CLIENT_IP_HEADER`): altrimenti LibreFolio vede ogni visitatore con l'indirizzo del proxy, e lo segnala nel log e nei controlli di sicurezza. Vedi [L'indirizzo del visitatore](../connection_proxy/visitor_address.md#client-address).

Nella configurazione del proxy, non comprimere di nuovo: LibreFolio comprime già con gzip (JSON delle API, JavaScript e CSS, pagine della documentazione) e invia immagini e flusso in tempo reale della ricerca degli asset così come sono.

---

## 🔗 Correlati {: #related }

- 📄 **[Guida all'installazione](../../user/installation.md)** — Prima installazione, Varianti dell'immagine
- 📄 **[Strumenti da riga di comando](../cli_tools/index.md)** — Applicare le migrazioni, Correzioni post-migrazione
- 📄 **[Backup](../cli_backup/docker.md#backup-docker)** — Backup con Docker
- 📄 **[Struttura del filesystem](../filesystem.md)** — Cosa sottoporre a backup
- 📄 **[Verifica della sicurezza della connessione](../connection_checks.md)** — Dietro un reverse proxy, L'indirizzo del visitatore
