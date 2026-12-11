# 🌍 Exposer en toute sécurité : accès public avec Funnel

LibreFolio sur internet avec Tailscale Funnel, à une adresse HTTPS publique, sans ouvrir de port sur votre routeur :

- la configuration unique de **Funnel et des ACL** dans la console Tailscale ;
- le **niveau 3** : une adresse pour LibreFolio, avec une commande sur le serveur ;
- le **[niveau 4](multi_funnel/index.md)** : une adresse par service, chacun avec son propre conteneur Docker.

Tailscale doit déjà être installé sur le serveur : pourquoi Tailscale, l’**étape 0** (l’installation) et les niveaux privés 1 et 2 se trouvent dans [Exposer en toute sécurité](../service_exposure.md).
`6040` est le port par défaut de LibreFolio : si vous définissez un autre `PORT` dans votre `.env`, utilisez ce nombre.

---

## 🔑 Activer Funnel et les ACL sur la console {: #enabling-funnel-and-acls-on-the-console }

**Configuration unique, requise par les niveaux 3 et 4.** Elle autorise Funnel dans les règles de contrôle d’accès (ACL) de l’ensemble de votre tailnet.

!!! warning "🔐 Avant de rendre le service public"

    Avec Funnel, n’importe qui sur internet peut ouvrir la page de connexion de LibreFolio.

    - Créez d’abord votre propre compte : tant qu’aucun compte n’existe, n’importe qui peut s’inscrire, et le premier compte inscrit devient l’administrateur.
    - Ensuite, une nouvelle instance ne laisse entrer les gens que par un lien d’invitation (l’**Inscription** est **Sur invitation** par défaut) : envoyez-en un à chaque personne.
    - Si l’**Inscription** dans les **Paramètres Globaux** est **Ouverte**, passez-la à **Sur invitation**, ou à **Fermée** si personne d’autre ne doit rejoindre ([Qui peut s’inscrire](../settings/registration.md)).

**Où : dans la console d’administration Tailscale, page [Access Controls](https://login.tailscale.com/admin/acls).**

1. Cliquez sur **Add node attribute**.
2. Remplissez le formulaire :

    | Champ | Valeur |
    |---|---|
    | **Targets** | Les nœuds autorisés à utiliser Funnel. **Nous suggérons `tag:external_access`** (vous le donnerez aux conteneurs du niveau 4) ou `autogroup:member` (tous les appareils de votre compte). |
    | **Attributes** | `funnel` |
    | **Note** | Quelques mots sur la raison d’être de la règle. |
    | **IP Pools, App, Capability, etc.** | Laissez-les vides ou à leurs valeurs par défaut. |

![Ajouter un attribut de nœud](../../static/tailscale-guide/TailscaleNodeAttribute.png)

Résultat : les nœuds listés peuvent activer Funnel. Cette règle n’est pas une clé d’authentification : les clés d’authentification (niveau 4) servent uniquement à enregistrer un nouvel appareil ou conteneur dans le tailnet.

??? example "📄 Afficher la configuration JSON complète des ACL pour activer Funnel"

    **Où : dans le fichier de politique du tailnet**, si vous préférez le modifier directement. Il active Funnel pour vos propres appareils et pour les conteneurs tagués `tag:external_access` :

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

## 🥈 Niveau 3 : adresse HTTPS publique avec Tailscale Funnel {: #level-3-public-https-address-with-tailscale-funnel }

**Idéal pour une adresse publique, sans VPN sur le client.** Funnel publie LibreFolio à l’adresse `https://<server-name>.your-tailnet.ts.net`, que n’importe qui ouvre **sans installer Tailscale**.
HTTPS est aussi ce qui vous permet d’[installer LibreFolio comme application (PWA)](../../user/pwa.md) sur votre téléphone.

**Avant de commencer :** effectuez la [configuration de Funnel et des ACL sur la console](#enabling-funnel-and-acls-on-the-console).

```mermaid
graph LR
    User["👤 Utilisateur (sans VPN)"] -->|Requête HTTPS| Funnel["☁️ Entrée Tailscale Funnel<br>(serveur public Tailscale)"]
    Funnel -->|Tunnel WireGuard| Server["🖥️ Serveur local (tailscaled)<br>(100.a.b.c)"]
    subgraph LAN ["Réseau local (LAN)"]
        Server -->|Redirection locale| LibreFolio["📊 LibreFolio (port 6040)"]
        Server -.->|"<font color='red'><b>Exposition impossible</b></font>"| Other["🔌 Autres services locaux (autres ports)"]
    end
    style LibreFolio fill:#d4edda,color:#1b1b1b,stroke:#28a745,stroke-width:2px;
    style Other fill:#f8d7da,color:#1b1b1b,stroke:#dc3545,stroke-width:2px;
    linkStyle 3 stroke:#dc3545,stroke-width:2px;
```

### ▶️ Étape 1 : démarrer le Funnel sur le serveur {: #step-1-start-the-funnel-on-the-server }

**Où : sur le serveur, dans un terminal.** Publiez le port local de LibreFolio :

```bash
tailscale funnel --bg 6040
```

Résultat : LibreFolio est servi à l’adresse `https://<server-name>.your-tailnet.ts.net` sur le port 443. `--bg` le maintient en fonctionnement après la fermeture du terminal ; `tailscale funnel reset` l’arrête.

- Aucune clé d’authentification : le serveur a déjà rejoint le tailnet à l’[étape 0](../service_exposure.md).
- Rien à configurer dans LibreFolio : Funnel envoie `X-Forwarded-Proto: https`, donc avec la valeur par défaut `SESSION_COOKIE_SECURE=auto`, le [cookie de session](../configuration/sessions.md#session-cookie-secure) est marqué `Secure`. `never` ne convient qu’à un proxy qui annonce HTTPS à un navigateur en HTTP simple, non chiffré.

### ✅ Étape 2 : approuver et attendre la propagation {: #step-2-approve-and-wait-for-propagation }

La première fois, le terminal avertit que Funnel n’est pas encore autorisé pour ce nœud :

```text
Funnel is enabled, but the list of allowed nodes in the tailnet policy file does not include the one you are using.
To give access to this node you can edit the tailnet policy file, or visit:

         https://login.tailscale.com/f/funnel?node=xxxxxx
```

1. **Dans le navigateur** : ouvrez le lien, connectez-vous à Tailscale et approuvez Funnel pour ce nœud.
2. **Dans le terminal du serveur** : votre URL publique apparaît.
3. **Depuis un réseau externe** : attendez quelques minutes que les enregistrements MagicDNS se propagent, puis ouvrez l’URL.

Pour vérifier le résultat : [Vérification de la sécurité de la connexion](../connection_checks.md#checklist).

⚠️ **Limites :** une machine a un seul nom public, partagé par chaque service qu’elle publie. Le niveau 4 donne à chaque service le sien.

---

## 🔗 Voir aussi {: #related }

- 📄 **[Exposer en toute sécurité](../service_exposure.md)** — Pourquoi ne pas faire une simple redirection de port ?, Étape 0 : installer Tailscale sur vos appareils, Niveau 1 : VPN privé point à point, …
- 🔗 **[Liens utiles](../service_exposure.md)** — La console Tailscale, les ACL et les guides officiels de Funnel et Docker
