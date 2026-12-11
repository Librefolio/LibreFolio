# 🥇 Niveau 4 : Multi-Funnel avec sidecars Docker {: #level-4-multi-funnel-with-docker-sidecars }

**Idéal pour les utilisateurs de Docker qui veulent une adresse publique par service.** Chaque service reçoit un petit conteneur Tailscale (un *sidecar*), un nœud du tailnet à part entière avec sa propre adresse `https://<name>.your-tailnet.ts.net`. Un script de démarrage installe **socat** dans le sidecar, qui transmet le trafic de Funnel vers l’IP LAN statique du service.

**Avant de commencer :** effectuez la [configuration de Funnel et des ACL sur la console](../index.md#enabling-funnel-and-acls-on-the-console).

⚠️ **Limites :** il faut un terminal et quelques modifications des fichiers Docker Compose.

??? info "🧰 Qu’est-ce que socat ?"

    **socat** (SOcket CAT) relaie les données entre deux connexions : il écoute sur un port à l’intérieur du conteneur Tailscale et transmet tout au port réel du service sur votre LAN.

Un sidecar pour chaque service que vous voulez publier, sur un hôte ou plusieurs ; la seule limite est le nombre d’appareils tagués de votre [offre Tailscale](https://tailscale.com/pricing). Ici, deux hôtes exécutent chacun deux sidecars :

```mermaid
graph LR
    User["👤 Utilisateur externe"] -->|HTTPS| Funnel1["☁️ Funnel 1<br>(librefolio.yourtailnet.ts.net)"]
    User -->|HTTPS| Funnel2["☁️ Funnel 2<br>(service1.yourtailnet.ts.net)"]
    User -->|HTTPS| Funnel3["☁️ Funnel 3<br>(service3.yourtailnet.ts.net)"]
    User -->|HTTPS| Funnel4["☁️ Funnel 4<br>(service4.yourtailnet.ts.net)"]
    
    Funnel1 -->|WireGuard| TSC1["🐳 Conteneur Tailscale 1<br>(100.101.x.x)"]
    Funnel2 -->|WireGuard| TSC2["🐳 Conteneur Tailscale 2<br>(100.102.x.x)"]
    Funnel3 -->|WireGuard| TSC3["🐳 Conteneur Tailscale 3<br>(100.103.x.x)"]
    Funnel4 -->|WireGuard| TSC4["🐳 Conteneur Tailscale 4<br>(100.104.x.x)"]
    
    subgraph LAN ["Réseau local (LAN) (192.168.1.0/24)"]
        subgraph Host2 ["Serveur 2 (ex. mini-PC - 192.168.1.10)"]
            TSC3 -->|socat: TCP/8080| Service3["🔌 Service 3<br>(192.168.1.10:8080)"]
            TSC4 -->|socat: TCP/9000| Service4["🔌 Service 4<br>(192.168.1.10:9000)"]
        end
        subgraph Host1 ["Serveur 1 (ex. NAS - 192.168.1.20)"]
            TSC1 -->|socat: TCP/6040| LibreFolio["📊 LibreFolio<br>(192.168.1.20:6040)"]
            TSC2 -->|socat: TCP/80| Service1["🔌 Service 1<br>(192.168.1.20:80)"]
        end
    end
    style LibreFolio fill:#d4edda,color:#1b1b1b,stroke:#28a745,stroke-width:2px;
```

## 🧭 Les étapes {: #steps }

Trois étapes, dans cet ordre :

1. [Préparer le dossier et le script](prepare.md#step-1-prepare-the-folder-and-the-script) : un dossier pour les nœuds Tailscale et le script de démarrage.
2. [Configurer Docker Compose](compose.md#step-2-configure-docker-compose) : le sidecar à côté du service dans son `docker-compose.yml`, avec sa clé d’authentification.
3. [Démarrer et approuver le Funnel](start.md#3-startup-and-approval) : démarrez la pile, approuvez le nœud, ouvrez l’adresse publique.

<nav class="lf-step-nav" markdown>
[1. Préparer le dossier et le script →](prepare.md){ .lf-step-nav__next }
</nav>
