# 🖼️ Protection des cadres {: #frame-protection }

Un autre site pourrait afficher LibreFolio dans un cadre caché et vous y faire cliquer à votre insu. C'est pourquoi
seules les pages propres à LibreFolio peuvent l'afficher dans un cadre. Le navigateur refuse toute autre page, sauf si
vous listez son adresse.

| Paramètre | Ce qu'il fait | Valeur par défaut |
| --- | --- | --- |
| `LIBREFOLIO_FRAME_PROTECTION` | Seules les pages autorisées peuvent afficher LibreFolio dans un cadre. | `true` |
| `LIBREFOLIO_FRAME_ANCESTORS` | Les adresses des autres pages qui sont autorisées. | aucune |

## 🏠 Afficher LibreFolio dans Home Assistant {: #frame-home-assistant }

1. **Dans le fichier `.env` de LibreFolio**, ajoutez l'adresse de **Home Assistant**, pas celle de LibreFolio :

    ```env
    LIBREFOLIO_FRAME_ANCESTORS=https://ha.example.org:8123
    ```

2. Redémarrez LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`.

3. **Dans Home Assistant**, ouvrez **Settings › Dashboards › Add dashboard**, choisissez le tableau
   de bord de type page web et donnez-lui l'adresse de **LibreFolio**, par exemple `https://ha.example.org:6040`. Home
   Assistant l'explique dans [Dashboards](https://www.home-assistant.io/dashboards/dashboards/).

Si vous ouvrez Home Assistant à une adresse publique et que l'adresse de LibreFolio mène à votre réseau domestique,
Chrome peut bloquer le cadre : s'il demande l'autorisation d'accéder aux appareils de votre réseau local, accordez-la.

!!! warning "La connexion ne fonctionne que si les deux adresses sont du même site"

    - **Même schéma** : les deux en `https` ou les deux en `http`. Un Home Assistant en `https` ne peut pas du tout
      afficher un LibreFolio en `http`.
    - **Même nom, ou même domaine** : un seul nom avec deux ports (`ha.example.org:8123` et `ha.example.org:6040`), ou
      deux noms d'un même domaine à vous (`ha.example.org` et `folio.example.org`).

    Sinon, le cadre affiche la page de connexion et la connexion ne fonctionne pas : le navigateur n'admet pas la
    connexion d'un site dans le cadre d'un autre. Deux noms sous un domaine partagé, comme `duckdns.org`, sont deux
    sites différents.

## ✍️ Écrire la liste {: #frame-ancestors }

Une ou plusieurs adresses, séparées par des virgules, chacune sous la forme `http://name`, `https://name`, avec `:port`
quand ce n'est pas le port habituel :

```env
LIBREFOLIO_FRAME_ANCESTORS=https://ha.example.org:8123,http://dashboard.lan:3000
```

Rien ne suit le nom et le port, pas même un `/`, et il n'y a pas de caractères génériques `*`. Un nom contient des
lettres, des chiffres, `-` et `.` ; écrivez une adresse IP sous la forme `192.168.1.10`, jamais sous la forme d'une
adresse IPv6. Une valeur non valide arrête le serveur au démarrage et indique de quelle adresse il s'agit.

Avec une liste, LibreFolio envoie `Content-Security-Policy: frame-ancestors 'self' …` avec vos adresses, et aucun
`X-Frame-Options`, un en-tête plus ancien qui ne peut pas les nommer. Sans liste, il envoie les deux en-têtes.

## 🔓 Désactiver la protection {: #frame-protection-off }

`LIBREFOLIO_FRAME_PROTECTION=false` permet à **n'importe quelle** page d'afficher LibreFolio dans un cadre, et la liste
n'a alors aucun effet. Préférez la liste : elle n'ouvre la porte qu'à vos propres pages.

## 🩺 Ce que disent les vérifications {: #frame-protection-check }

C'est la vérification `platform.frame_protection` des [vérifications au démarrage](startup_checks.md#startup-checks),
également listée dans **Paramètres › Administration › Sécurité** :

| Protection | Liste | La vérification |
| --- | --- | --- |
| Activée | avec ou sans | Réussie, parmi les [contrôles réussis](../settings/security_tab.md#security-passed). |
| Désactivée | aucune | Une information : n'importe quel site peut afficher LibreFolio dans un cadre. |
| Désactivée | avec des adresses | Un avertissement : la liste n'a aucun effet. |

Les règles que [LibreFolio applique à ses pages](csp.md#csp) (`object-src`, `base-uri`, `form-action`) ne dépendent pas
de ces paramètres.
