# 🗝️ La clé d'instance {: #instance-key }

Un secret par installation : LibreFolio en dérive ses propres clés de chiffrement. Il n'y a rien à configurer. LibreFolio utilise la première clé qu'il trouve :

1. `LIBREFOLIO_INSTANCE_KEY`, la clé elle-même ;
2. `LIBREFOLIO_INSTANCE_KEY_FILE`, un fichier qui la contient, comme un secret Docker ;
3. `secrets/instance.key` dans le répertoire de données, que LibreFolio crée la première fois qu'il en a besoin : 43 caractères aléatoires, dans un dossier et un fichier que seul l'utilisateur exécutant LibreFolio peut ouvrir (`0700` et `0600`).

**Pour fournir votre propre clé**, par exemple dans le cloud, depuis l'environnement ou depuis un secret Docker plutôt que depuis le répertoire de données. Chaque instance a sa propre clé : ne partagez jamais une même clé entre plusieurs instances.

1. **Depuis un terminal**, générez la clé :

    ```bash
    python3 -c "import secrets; print(secrets.token_urlsafe(32))"
    ```

    Vous obtenez une clé aléatoire d'au moins 32 caractères, le minimum. N'utilisez jamais une phrase secrète : les clés que LibreFolio en dérive ne sont pas plus solides que la phrase secrète. Si LibreFolio a déjà créé `secrets/instance.key`, ne générez rien : utilisez son contenu comme valeur, car définir `LIBREFOLIO_INSTANCE_KEY` alors que `secrets/instance.key` existe déjà change la clé.

2. **Dans `.env` ou dans l'environnement du conteneur**, définissez la clé, ou enregistrez-la dans un fichier et indiquez le chemin, comme dans l'[exemple Docker](secrets.md#secret-files) :

    ```env
    LIBREFOLIO_INSTANCE_KEY=<key>
    # or
    LIBREFOLIO_INSTANCE_KEY_FILE=/run/secrets/instance_key
    ```

3. Redémarrez LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`.

!!! warning "🔑 Ne changez ni ne supprimez jamais la clé une fois utilisée"

    Seule la même clé peut relire ce qui a été chiffré avec elle.

    - Sauvegardez `secrets/` avec le reste du répertoire de données, et gardez les copies aussi privées que la base de données : [Sauvegarde](../filesystem.md#backup).
    - Une fois la clé en place, LibreFolio ne peut pas distinguer un `instance.key` perdu d'une première utilisation : il crée une nouvelle clé, et ce que l'ancienne chiffrait ne peut plus être lu. Lorsque vous restaurez les données, remettez `secrets/` avec elles avant de redémarrer LibreFolio. Ne démarrez jamais LibreFolio sur des données restaurées sans leur `secrets/`.
    - Si LibreFolio a déjà créé une nouvelle clé : arrêtez-le, remplacez la nouvelle clé par votre copie de `instance.key` et redémarrez-le, avant que quiconque ne saisisse à nouveau un [secret de plugin](plugin_settings.md#plugin-secrets) : un secret saisi sous la nouvelle clé deviendrait illisible une fois l'ancienne revenue.
    - `instance.key` présent mais endommagé ou inaccessible : LibreFolio enregistre une erreur et ne le remplace jamais. Que faire : [Contrôles au démarrage](../configuration_security/startup_checks.md#startup-checks).

---

## 🔏 Le contrôle de la clé {: #instance-key-check }

À côté de la clé, LibreFolio conserve une **valeur de contrôle** : `secrets/instance.key.check` dans le répertoire de données (dossier `0700`, fichier `0600`), une courte empreinte de la clé à partir de laquelle la clé ne peut pas être retrouvée.

À chaque démarrage, il compare l'empreinte de la clé qu'il possède maintenant à celle qui est stockée : elles diffèrent lorsqu'il démarre avec **une clé autre que celle avec laquelle les données ont été écrites** (une machine qui a reçu la mauvaise clé, un fichier de clé remplacé par un nouveau).

```mermaid
flowchart TD
    S([LibreFolio démarre]) --> A{LIBREFOLIO_INSTANCE_KEY_ACCEPT définie ?}
    A -- oui --> R[Valeur de contrôle remplacée,<br>avertissement dans le journal]
    A -- non --> F{Valeur de contrôle stockée ?}
    F -- oui --> M{Même empreinte ?}
    M -- oui --> OK[ok]
    M -- non --> E[Erreur dans le journal,<br>l'onglet Sécurité l'indique]
    F -- non --> P{Secrets de plugins enregistrés,<br>et la clé n'en lit aucun ?}
    P -- oui --> E
    P -- non --> W[Valeur de contrôle écrite]
```

Une fois une valeur de contrôle stockée, seule `LIBREFOLIO_INSTANCE_KEY_ACCEPT` la remplace : sans elle, une clé différente est seulement signalée.

- **Le premier démarrage** écrit le fichier. Il ne l'écrit pas si des secrets de plugins enregistrés existent déjà et que la clé actuelle n'en lit aucun : il prendrait la mauvaise clé pour la bonne. Le contrôle indique alors que la clé ne correspond pas jusqu'à ce que vous remettiez la bonne.
- **Avec une clé qui ne correspond pas** : une erreur dans le journal au démarrage, et l'onglet **Sécurité** de Paramètres › Administration l'indique (le contrôle est `platform.instance_key_check`). **L'instance continue de fonctionner** : vos données ne dépendent pas de cette clé, seuls les secrets de plugins enregistrés en dépendent.

**La solution consiste à remettre la bonne clé.**

1. **Dans `.env` ou dans l'environnement du conteneur** (`LIBREFOLIO_INSTANCE_KEY` ou son `_FILE`), ou **dans le répertoire de données** (`secrets/instance.key`), remettez la clé avec laquelle les données ont été écrites.
2. Redémarrez LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`. La réponse suivante est `ok`, sans rien d'autre à faire.

**Pour changer réellement la clé**, par exemple lorsque vous décidez que les anciens secrets sont perdus et que les secrets de plugins sont saisis à nouveau :

1. **Dans `.env` ou dans l'environnement du conteneur**, ajoutez, pour **un seul démarrage** :

    ```env
    LIBREFOLIO_INSTANCE_KEY_ACCEPT=1
    ```

    Valeurs : `1` ou `0`, `true` ou `false`, `yes` ou `no`, `on` ou `off` ; toute autre valeur arrête le démarrage, en nommant la variable.

2. Redémarrez LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`. Ce démarrage remplace la valeur de contrôle stockée par celle de la clé qu'il possède, et enregistre un avertissement.

3. **Supprimez la variable et redémarrez à nouveau.** Tant qu'elle est définie, chaque démarrage accepte la clé qu'il possède et la protection ne fait rien ; l'avertissement est enregistré à chaque démarrage, en guise de rappel.

!!! note "📏 Ce que le contrôle ne peut pas voir"

    - Sans valeur de contrôle stockée et sans aucun secret de plugin enregistré, il n'y a rien à comparer : la réponse est `ok`. Le premier démarrage d'une instance dont la clé était déjà erronée ne peut pas être décelé ; à partir de là, la valeur stockée la protège.
    - Si les données reviennent sans leur dossier `secrets/`, la valeur est réécrite au démarrage suivant ; tant qu'elle manque, ce sont les secrets de plugins qui décident.
    - Une valeur de contrôle illisible (un problème de permissions, un fichier endommagé) n'empêche jamais une sauvegarde : la réponse est `ok` et le journal contient un avertissement, une seule fois.
