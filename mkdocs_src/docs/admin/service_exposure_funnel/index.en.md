# 🌍 Exposing Securely: Public Access with Funnel

LibreFolio on the internet with Tailscale Funnel, at a public HTTPS address, with no port opened on your router:

- the one-time setup of **Funnel and the ACLs** in the Tailscale console;
- **Level 3**: one address for LibreFolio, with one command on the server;
- **[Level 4](multi_funnel/index.md)**: one address per service, each with its own Docker container.

Tailscale must already be installed on the server: why Tailscale, **Step 0** (the installation) and the private Levels 1 and 2 are in [Exposing Securely](../service_exposure.md).
`6040` is LibreFolio's default port: if you set a different `PORT` in your `.env`, use that number.

---

## 🔑 Enabling Funnel and ACLs on the console {: #enabling-funnel-and-acls-on-the-console }

**One-time setup, needed by Levels 3 and 4.** It allows Funnel in the access control rules (ACLs) of your whole tailnet.

!!! warning "🔐 Before you make the service public"

    With Funnel, anyone on the internet can open LibreFolio's login page.

    - Create your own account first: until one exists, anyone can register, and the first account registered becomes the administrator.
    - After that, a new instance lets people in only with an invitation link (**Registration** is **By invitation** by default): send one to each person.
    - If **Registration** in **Global Settings** is **Open**, switch it to **By invitation**, or to **Closed** if nobody else should join ([Who Can Sign Up](../settings/registration.md)).

**Where: in the Tailscale admin console, [Access Controls](https://login.tailscale.com/admin/acls) page.**

1. Click **Add node attribute**.
2. Fill in the form:

    | Field | Value |
    |---|---|
    | **Targets** | The nodes allowed to use Funnel. **We suggest `tag:external_access`** (you will give it to the Level 4 containers) or `autogroup:member` (all the devices of your account). |
    | **Attributes** | `funnel` |
    | **Note** | A few words on why the rule exists. |
    | **IP Pools, App, Capability, etc.** | Leave them empty or at their default values. |

![Add node attribute](../../static/tailscale-guide/TailscaleNodeAttribute.png)

Result: the nodes listed can turn Funnel on. This rule is not an auth key: auth keys (Level 4) only register a new device or container in the tailnet.

??? example "📄 View the complete ACL JSON configuration to enable Funnel"

    **Where: in the tailnet policy file**, if you prefer to edit it directly. It enables Funnel for your own devices and for the containers tagged `tag:external_access`:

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

## 🥈 Level 3: Public HTTPS address with Tailscale Funnel {: #level-3-public-https-address-with-tailscale-funnel }

**Best for a public address, with no VPN on the client.** Funnel publishes LibreFolio at `https://<server-name>.your-tailnet.ts.net`, which anyone opens **without installing Tailscale**.
HTTPS is also what lets you [install LibreFolio as an app (PWA)](../../user/pwa.md) on your phone.

**Before you start:** complete [Funnel and ACLs on the console](#enabling-funnel-and-acls-on-the-console).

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

### ▶️ Step 1: Start the Funnel on the server {: #step-1-start-the-funnel-on-the-server }

**Where: on the server, in a terminal.** Publish LibreFolio's local port:

```bash
tailscale funnel --bg 6040
```

Result: LibreFolio is served at `https://<server-name>.your-tailnet.ts.net` on port 443. `--bg` keeps it running after you close the terminal; `tailscale funnel reset` stops it.

- No auth key: the server already joined the tailnet in [Step 0](../service_exposure.md).
- Nothing to configure in LibreFolio: Funnel sends `X-Forwarded-Proto: https`, so with the default `SESSION_COOKIE_SECURE=auto` the [session cookie](../configuration/sessions.md#session-cookie-secure) is marked `Secure`. `never` is only for a proxy that claims HTTPS to a browser on plain, unencrypted HTTP.

### ✅ Step 2: Approve and wait for propagation {: #step-2-approve-and-wait-for-propagation }

The first time, the terminal warns that Funnel is not yet allowed for this node:

```text
Funnel is enabled, but the list of allowed nodes in the tailnet policy file does not include the one you are using.
To give access to this node you can edit the tailnet policy file, or visit:

         https://login.tailscale.com/f/funnel?node=xxxxxx
```

1. **In the browser**: open the link, log in to Tailscale and approve Funnel for this node.
2. **In the server's terminal**: your public URL appears.
3. **From an outside network**: wait a few minutes for the MagicDNS records to propagate, then open the URL.

To check the result: [Checking Connection Security](../connection_checks.md#checklist).

⚠️ **Limits:** one machine has one public name, shared by every service it publishes. Level 4 gives each service its own.

---

## 🔗 Related {: #related }

- 📄 **[Exposing Securely](../service_exposure.md)** — Why not plain port forwarding?, Step 0: Install Tailscale on your devices, Level 1: Private point-to-point VPN, …
- 🔗 **[Useful links](../service_exposure.md)** — The Tailscale console, the ACLs and the official guides to Funnel and Docker
