# 🧩 Paramètres des plugins {: #plugin-settings }

Un plugin peut demander ses propres paramètres : la clé API d'une source de données payante, une région, une préférence. Plusieurs des plugins fournis avec LibreFolio ont des paramètres :

- **des préférences personnelles**, comme la préférence de recherche de justETF et Borsa Italiana ;
- **des paramètres propres à l'instance** qu'un administrateur doit définir : les fournisseurs de taux de change Banxico (le jeton API) et BoK (la clé API ECOS) ne peuvent pas fonctionner sans, et CoinGecko utilise une clé API partagée et un intervalle d'actualisation des prix.

Deux types :

| Type | Qui l'enregistre | Qui le lit | Depuis une variable d'environnement |
| --- | --- | --- | --- |
| **Propre à l'instance** | uniquement un administrateur | chaque utilisateur lit une valeur en clair ; s'agissant d'une valeur secrète, comme une clé API, il sait seulement si elle est définie | oui : [Les variables](#plugin-variables) |
| **Personnel** | uniquement cet utilisateur | uniquement cet utilisateur ; les administrateurs ne le voient jamais | non |

**Où les modifier** : dans **Paramètres › Plugins**, un onglet accessible à chaque utilisateur : chacun y gère ses paramètres personnels, seuls les administrateurs peuvent modifier les paramètres propres à l'instance (les autres utilisateurs les voient en lecture seule).

<div class="screenshot-container" style="max-width: 800px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="plugins" alt="Paramètres › Plugins pour un utilisateur : les paramètres personnels de Borsa Italiana, justETF et CSV générique, chacun avec son badge Configuré, Abandonner et Enregistrer"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Dans la boîte de dialogue d'un actif, **Configurer**, à côté du fournisseur de prix choisi, ouvre le même formulaire pour ce seul fournisseur. Ce que l'onglet affiche, paramètre par paramètre : [Paramètres des plugins](../../user/settings/plugins/index.md) dans le manuel utilisateur.

Les plugins qui ont des paramètres, avec les clés de leurs paramètres, sont listés par `GET /api/v1/settings/plugins` pour tout utilisateur connecté.

---

## 🏷️ Les variables {: #plugin-variables }

**Où** : dans `.env` ou dans l'environnement du conteneur, comme les autres options ; uniquement pour les paramètres propres à l'instance. Le nom de la variable :

```text
LIBREFOLIO_PLUGIN_<KIND>_<PLUGIN CODE>_<SETTING KEY>
```

- `<KIND>` est la famille du plugin : `ASSET` pour un fournisseur de prix, `FX` pour un fournisseur de taux de change, `BRIM` pour un plugin d'import de courtier, `ENRICHER` pour un enrichisseur. Seuls les paramètres propres à l'instance ont une variable ; une famille qui n'a que des paramètres personnels (un outil) n'en a donc aucune.
- Un *groupe partagé* de paramètres, lu par plus d'un plugin, utilise `GROUP` comme famille et le nom du groupe comme code : la clé CoinGecko, partagée par le fournisseur de prix et l'enrichisseur, est `LIBREFOLIO_PLUGIN_GROUP_COINGECKO_API_KEY`.
- Tout en majuscules ; chaque caractère autre qu'une lettre ou un chiffre devient `_`. Le paramètre `api_key` du fournisseur de prix `my_provider` :

    ```env
    LIBREFOLIO_PLUGIN_ASSET_MY_PROVIDER_API_KEY=<value>
    ```

- Chaque variable a aussi une forme `_FILE` : le chemin d'un fichier qui contient la valeur, comme un secret Docker, lu comme dans [Secrets dans des fichiers](secrets.md#secret-files). Un fichier illisible n'arrête jamais le serveur : voir [ci-dessous](#plugin-variable-lock).
- Pour un paramètre secret, un plugin peut aussi accepter un autre nom qui lui est propre pour la variable. Si les deux sont définies, le nom ci-dessus l'emporte.

Redémarrez ensuite LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`.

---

## 🔒 Une variable verrouille le paramètre {: #plugin-variable-lock }

Tant que sa variable est définie, un paramètre prend sa valeur depuis celle-ci et personne ne peut le modifier depuis LibreFolio : un enregistrement est refusé (`LOCKED_BY_ENV`), et une valeur enregistrée auparavant est ignorée jusqu'à ce que vous supprimiez la variable et redémarriez.

**Paramètres › Plugins** affiche le paramètre en lecture seule ; un secret s'affiche uniquement comme *Défini* : *Défini par la variable du serveur* et le nom de la variable pour les administrateurs, *Défini par le serveur* pour les autres utilisateurs.

**Une valeur erronée** — c'est-à-dire une valeur que le paramètre n'accepte pas — ou un `_FILE` illisible verrouille tout de même le paramètre, et le plugin n'est alors pas configuré : LibreFolio refuse toute requête qui lui est adressée, même lorsque le paramètre est facultatif, jusqu'à ce que vous corrigiez la variable. Il n'utilise jamais de fallback : ni la valeur enregistrée ni la valeur par défaut du plugin n'est utilisée.

- Dans le journal, un avertissement une fois par processus serveur : `Plugin setting variable invalid: the plugin is not configured until it is fixed`, avec la variable et la raison, jamais la valeur.
- Dans **Paramètres › Plugins**, le badge du plugin indique **À configurer** et le paramètre indique que sa variable est invalide.

Corrigez la valeur **dans `.env` ou dans l'environnement du conteneur**, puis redémarrez LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`.

---

## 🔐 Secrets enregistrés et clé d'instance {: #plugin-secrets }

Un paramètre enregistré dans LibreFolio est conservé dans la base de données. Un paramètre secret est d'abord chiffré (AES-256-GCM) avec une clé dérivée de la [clé d'instance](instance_key.md#instance-key), et n'est plus jamais affiché, pas même à celui qui l'a enregistré : **Paramètres › Plugins** indique seulement s'il est défini, *Défini le*, et la date à laquelle il a été enregistré.

Une valeur fournie par une variable, secrète ou non, n'est jamais enregistrée dans la base de données.

**Si la clé d'instance change**, les secrets enregistrés ne peuvent plus être lus. LibreFolio les conserve, les signale comme illisibles et n'utilise jamais une valeur erronée. L'onglet l'indique sous chacun d'eux : *Enregistré, mais la clé de cette instance ne peut pas le lire. Si un administrateur peut remettre l'ancienne clé, c'est la priorité ; sinon, saisissez-le à nouveau.*

Depuis le premier démarrage après le changement, et à chaque démarrage jusqu'à ce qu'ils soient saisis à nouveau ou que l'ancienne clé soit revenue, le journal contient une erreur qui recense les secrets propres à l'instance, s'il y en a : [Contrôles au démarrage](../configuration_security/startup_checks.md#startup-checks).

| Situation | Que faire |
| --- | --- |
| Vous avez encore l'ancienne clé | Remettez-la, avant que quiconque ne saisisse à nouveau les secrets ([La clé d'instance](instance_key.md#instance-key) explique pourquoi). |
| Vous ne l'avez plus | Saisissez à nouveau chaque secret dans **Paramètres › Plugins**. |
| Vous voulez les transférer vers une autre installation, qui conserve sa propre clé | **Depuis un terminal, sur cette installation**, restaurez une sauvegarde avec l'ancienne clé : `backup restore` avec `--instance-key-file` les rechiffre avec la clé de cette installation ([La clé d'instance d'une autre installation](../cli_backup/instance_key.md#backup-restore-instance-key)). |

**Si `secrets/instance.key` est endommagé ou inaccessible**, LibreFolio démarre quand même, avec une erreur issue des [contrôles au démarrage](../configuration_security/startup_checks.md#startup-checks) ; une clé que vous avez définie vous-même et qui ne peut pas être utilisée arrête en revanche le démarrage. Jusqu'à ce que vous le corrigiez :

- chaque secret enregistré est signalé comme illisible, et les plugins fonctionnent sans eux : un plugin qui en a besoin répond qu'il n'est pas configuré ;
- les secrets fournis par des variables continuent de fonctionner ;
- un nouveau secret ne peut pas être enregistré : l'onglet répond *Les secrets ne peuvent pas être enregistrés : la clé de cette instance ne peut pas être utilisée (voir les contrôles de configuration).*, et rien de cet enregistrement n'est écrit ;
- le journal contient une erreur de plus, la première fois que chaque processus serveur a besoin d'un secret enregistré : `Plugin secrets unreadable: the instance key cannot be used (see the configuration checks)`.

Corrigez le fichier **dans le répertoire de données**, ou restaurez-le depuis une sauvegarde : les secrets enregistrés reviennent. Une nouvelle clé ne les fait pas revenir : il faudrait les saisir à nouveau.

!!! warning "🗄️ La base de données et la clé dans le même dossier"

    La base de données (`sqlite/app.db`) et la clé d'instance que LibreFolio génère (`secrets/instance.key`) se trouvent dans le même [répertoire de données](../filesystem.md) : quiconque obtient les deux, le dossier lui-même ou une copie de celui-ci, peut lire chaque secret enregistré.

    - Gardez le répertoire de données, et chaque copie de celui-ci, privé.
    - Mieux encore, fournissez la clé d'instance depuis un gestionnaire de secrets, avec `LIBREFOLIO_INSTANCE_KEY_FILE` (un secret Docker) ou `LIBREFOLIO_INSTANCE_KEY` : LibreFolio ne l'écrit alors jamais dans le répertoire de données. Si `secrets/instance.key` existe déjà, utilisez son contenu comme valeur ([La clé d'instance](instance_key.md#instance-key)) : une autre clé rendrait les secrets enregistrés illisibles.
