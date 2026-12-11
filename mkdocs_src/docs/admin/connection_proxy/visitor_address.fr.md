# 🧭 L'adresse du visiteur derrière un proxy

Derrière un proxy, LibreFolio voit l’adresse du proxy tant que vous ne lui parlez pas du proxy : d’abord ce qui arrive à l’adresse en chemin,
ensuite pourquoi elle compte et comment la définir.

## 🛤️ Ce qui arrive à l’adresse du visiteur {: #address-path }

```mermaid
flowchart LR
    V["👤 Visiteur<br>203.0.113.7"] --> P["🔀 Proxy<br>ajoute X-Forwarded-For"]
    P -->|"nouvelle connexion"| U["📊 uvicorn"]
    U -->|"avant"| B["voit le proxy"]
    U -->|"après"| A["voit 203.0.113.7"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class B no
    class A ok
```

Le visiteur se connecte au proxy. Le proxy ouvre sa propre connexion vers LibreFolio et écrit l’adresse du
visiteur dans `X-Forwarded-For`. uvicorn, le serveur web de LibreFolio, voit la connexion arriver du proxy.

**Avant :** uvicorn ignore `X-Forwarded-For`, car par défaut il ne le croit que s’il vient de `127.0.0.1`.
Pour LibreFolio, tous les visiteurs ont l’adresse du proxy.

**Après :** l’adresse du proxy est dans `FORWARDED_ALLOW_IPS`. Quand une connexion vient de là, uvicorn lit
`X-Forwarded-For` et utilise cette adresse comme celle du visiteur.

**Un proxy avec son propre en-tête**, comme Fly.io avec `Fly-Client-IP` : uvicorn ne le lit pas.
C’est LibreFolio qui le lit, quand `LIBREFOLIO_CLIENT_IP_HEADER` le nomme.

**Pourquoi c’est important :** les limites sur les connexions échouées et sur les e-mails comptent par adresse ([section suivante](#client-address)).

**Lire le journal.** uvicorn écrit une ligne par requête, qui commence par l’adresse qu’il voit :

| Ligne du journal | Ce qu’elle signifie |
| --- | --- |
| `172.18.0.2:51234 - "GET … HTTP/1.1" 200 OK` | Avant : l’adresse du proxy, avec le port de sa connexion. |
| `203.0.113.7:0 - "GET … HTTP/1.1" 200 OK` | Après : l’adresse du visiteur. Le port est `0` car l’en-tête ne porte que l’adresse. |
| `127.0.0.1:<port> - "GET /api/v1/system/health HTTP/1.1" 200 OK` | Le contrôle de santé de Docker, effectué à l’intérieur du conteneur : laissez-le de côté. |

Avec `LIBREFOLIO_CLIENT_IP_HEADER`, le journal ne change pas : uvicorn continue d’écrire l’adresse du proxy.
Seules les limites de LibreFolio utilisent l’en-tête.

---

## 🧭 L’adresse du visiteur {: #client-address }

LibreFolio limite certaines requêtes par adresse de visiteur :

- les connexions échouées ([Connexions échouées](../configuration_accounts/login_limit.md#login-limit)) ;
- les e-mails d’inscription, **Renvoyer le lien** et les mots de passe oubliés ([E-mail](../email/index.md)).

Derrière un proxy inverse, les connexions proviennent du proxy : si LibreFolio n’apprend pas l’adresse de chaque
visiteur, tous partagent celle du proxy, et un seul décompte :

- **Proxy sur une adresse publique** : 50 connexions échouées via le proxy, de n’importe qui, refuseraient toute
  tentative de connexion passant par lui, y compris avec le bon mot de passe, pendant jusqu’à 15 minutes.
- **Proxy sur une adresse locale**, comme un conteneur proxy devant l’image Docker : LibreFolio exclut alors ces
  connexions du décompte par adresse et ne les compte que par nom d’utilisateur ou par adresse e-mail, un seul compteur pour tous ceux qui sont derrière le proxy
  ([Quand LibreFolio ne fait pas confiance à votre proxy](untrusted_proxy.md#untrusted-proxy)).

Permettez à LibreFolio d’apprendre l’adresse de chaque visiteur **dans le `.env` de LibreFolio** (ou dans
l’environnement du conteneur), avec l’une de ces deux variables :

| Variable | Quand | Valeur |
| --- | --- | --- |
| `FORWARDED_ALLOW_IPS` | Le proxy transmet l’adresse du visiteur dans `X-Forwarded-For` : uvicorn, le serveur web de LibreFolio, ne la lit que sur les connexions qui proviennent d’une adresse listée ici (`127.0.0.1` lorsque la variable n’est pas définie). | L’adresse du proxy **telle que LibreFolio la voit**, ou son réseau. Avec Docker : l’adresse du conteneur proxy ou de son réseau Docker, comme `172.18.0.0/16` (`docker network inspect`, avec le nom du réseau, montre les deux). Guide : [Mots de passe oubliés](../email_flows/forgot_password.md#forgot-password). |
| `LIBREFOLIO_CLIENT_IP_HEADER` | Le proxy écrit l’adresse du visiteur dans un en-tête qui lui est propre. | Le nom de cet en-tête : `Fly-Client-IP` (Fly.io), `X-Real-IP` (Nginx). |

Après chaque modification de `.env`, redémarrez LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`.
Sur l’hôte, redémarrez `./dev.py server`. LibreFolio lit la variable une fois par processus serveur.

!!! warning "⚠️ Ne faites confiance qu’aux adresses utilisées par votre seul proxy"

    Dans `FORWARDED_ALLOW_IPS`, un réseau entier inclut sa passerelle, qui est aussi l’adresse des connexions
    établies sur le serveur lui-même ([Tailscale avec Docker](tailscale_docker.md#tailscale)).

!!! warning "🚧 Uniquement lorsque chaque requête passe par le proxy"

    LibreFolio fait confiance à l’en-tête de `LIBREFOLIO_CLIENT_IP_HEADER`, quel que soit son émetteur.
    Ne définissez la variable que si vos visiteurs n’atteignent LibreFolio qu’à travers ce proxy.
    Quiconque l’atteint directement, sur son port (`PORT`, 6040 par défaut) ou par tout autre
    chemin, peut envoyer l’en-tête et choisir n’importe quelle adresse : pour contourner les limites ou pour consommer
    celles de quelqu’un d’autre.

??? note "📏 Règles de `LIBREFOLIO_CLIENT_IP_HEADER`"

    - **Une seule adresse, écrite par le proxy lui-même.** Jamais une valeur que le proxy transmet depuis le visiteur.
    - **`X-Forwarded-For` et `Forwarded` sont refusés** : ils contiennent une liste dont la première adresse est choisie par le
      visiteur. Pour `X-Forwarded-For`, listez plutôt votre proxy dans `FORWARDED_ALLOW_IPS`.
    - **Une valeur incorrecte empêche le serveur de démarrer**, avec une erreur qui nomme la variable.
      Incorrect : l’un de ces deux en-têtes, ou une valeur qui n’est pas le nom d’un en-tête (un espace, un `:`).
      La casse et les espaces autour du nom n’ont pas d’importance. Une valeur vide équivaut à ne pas la définir.
    - **Requête sans l’en-tête** → comptée avec l’adresse de la connexion.
    - **En-tête que LibreFolio ne peut pas utiliser** → compté avec l’adresse de la connexion.
      Inutilisable : la requête le contient deux fois, ou il contient une liste, une adresse avec un port ou
      autre chose qu’une seule adresse IP. Le journal contient un avertissement par processus serveur :

        ```text
        Client address header unusable: using the connection's address
        ```

        Avec le nom de l’en-tête dans `header`, le nombre de fois où la requête l’a contenu dans `lines` et la longueur
        totale de ces lignes dans `length` ; jamais la valeur elle-même. Vérifiez comment votre proxy définit l’en-tête.

    - **Aucun profil ne la définit** : l’en-tête dépend du proxy devant chaque instance.
    - **L’indicateur ne l’utilise pas** : il continue de lire `X-Forwarded-For`, comme
      l’explique [La vue du serveur](../connection_checks.md#server-view).
