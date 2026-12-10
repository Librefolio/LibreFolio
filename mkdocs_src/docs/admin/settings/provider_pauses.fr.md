# ⏸️ Pauses des fournisseurs {: #provider-pauses }

Lorsqu'un fournisseur de prix ou de taux (Yahoo Finance, la Banque centrale européenne…) répond « trop de requêtes » (HTTP 429), LibreFolio le met en pause : jusqu'à la fin de la pause, aucune requête ne l'atteint, ni du [planificateur de données de marché](scheduler.md#market-data-scheduler) ni d'un utilisateur. Une pause vaut pour tous les utilisateurs et toutes les tâches du serveur.

Les pauses sont activées par défaut. `LIBREFOLIO_PROVIDER_COOLDOWN_BASE_SECONDS=0` les désactive.

**Où :** **dans le fichier `.env`** (ou dans l'environnement du conteneur). Voici les valeurs par défaut :

```env
LIBREFOLIO_PROVIDER_COOLDOWN_BASE_SECONDS=60
LIBREFOLIO_PROVIDER_COOLDOWN_MAX_SECONDS=3600
```

| Variable | Défaut | Ce qu'elle fait |
| --- | --- | --- |
| `LIBREFOLIO_PROVIDER_COOLDOWN_BASE_SECONDS` | `60` | La première pause, en secondes, doublée à chaque refus consécutif : un nombre entier de `0` à `86400` (un jour). `0` désactive les pauses. |
| `LIBREFOLIO_PROVIDER_COOLDOWN_MAX_SECONDS` | `3600` | La pause la plus longue que le doublement atteint, en secondes : un nombre entier de `1` à `86400`, pas inférieur à la première pause tant que les pauses sont activées. Un `Retry-After` d'un fournisseur peut encore demander davantage, jusqu'à un jour. |

Redémarrez LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`.

- Une valeur que LibreFolio ne peut pas utiliser n'arrête pas le serveur : le journal contient une erreur ([Dans le journal](#provider-pauses-log)) et les deux valeurs par défaut s'appliquent, 60 et 3600 : les pauses restent activées.
- Avec les pauses désactivées, chaque requête repart vers le fournisseur ; le planificateur compte toujours une requête refusée comme différée ([ci-dessous](#provider-pauses-effects)).

---

## ⏱️ Combien de temps dure une pause {: #provider-pauses-length }

- **Le premier refus** met le fournisseur en pause pendant `LIBREFOLIO_PROVIDER_COOLDOWN_BASE_SECONDS`, 60 secondes par défaut.
- **Chaque refus consécutif** double la pause, jusqu'à `LIBREFOLIO_PROVIDER_COOLDOWN_MAX_SECONDS`. Avec les valeurs par défaut : 2 minutes, puis 4, 8, 16 et 32, puis une heure à chaque nouveau refus. Les requêtes refusées ensemble comptent pour un seul refus.
- **Un `Retry-After`**, lorsque le fournisseur en envoie un, est la pause la plus courte que prend LibreFolio : il est respecté même au-delà de la pause maximale, jusqu'à un jour.
- **Un supplément aléatoire** allant jusqu'à 10 % est ajouté à chaque pause, sans jamais dépasser un jour.
- **Lorsqu'une pause se termine**, une requête passe pour tester le fournisseur ; les autres comptent toujours comme en pause jusqu'à ce qu'elle ait un résultat, une minute au plus. Une réponse met fin à la série : le refus suivant repart de la première pause. Il en va de même pour un refus qui survient, depuis la fin de la pause précédente, après un intervalle plus long que la pause maximale.
- **Une pause vaut pour tout le fournisseur**, sauf avec le CSS Scraper : un site qui refuse ne met en pause que les pages de ce site ; les autres sites sont toujours lus.

---

## 👀 Qui attend, et ce que vous voyez {: #provider-pauses-effects }

| Où | Pendant une pause |
| --- | --- |
| 🕐 [Planificateur de données de marché](scheduler.md#market-data-scheduler) | Les actifs et les paires FX d'un fournisseur en pause sont **différés** : ni mis à jour ni en échec, et leur tâche est **Partielle**. La tâche s'exécute à nouveau lorsque la première de ces pauses se termine, ou à son heure habituelle si celle-ci survient avant. Comment **État du planificateur** et le **Journal d'exécution du planificateur** l'affichent : [Lire le journal du planificateur](scheduler.md#read-the-scheduler-log). |
| 💰 Prix live, dans la liste des actifs et sur la page d'un actif | Le dernier prix stocké reste, sans nouveau message. Lorsque tous les actifs que la page interroge ont leur fournisseur en pause, la page ne se réinterroge d'elle-même qu'une fois la première de ces pauses terminée ; tant qu'un fournisseur répond encore, le rafraîchissement continue et LibreFolio n'appelle pas ceux qui sont en pause. Après un rafraîchissement qui échoue, le suivant attend deux fois plus longtemps, et ainsi de suite jusqu'à dix minutes, jusqu'à ce qu'un fonctionne à nouveau. |
| 🔌 **Tester la configuration**, dans la boîte de dialogue d'un actif | ⚠️ *En pause pour trop de requêtes jusqu'à …*, avec l'heure à laquelle la pause se termine ; le test réussit tout de même. Voir [Connecter un fournisseur de prix](../../user/assets/create-edit/index.md). |
| 🔎 Recherche d'actifs | Un fournisseur en pause ne renvoie aucun résultat jusqu'à la fin de sa pause ; les autres répondent comme d'habitude. |
| 💱 Taux de change | Un fournisseur en pause compte comme une route en échec : une paire disposant d'une autre route y obtient son taux, comme lorsqu'une banque centrale ne répond pas ([Configuration du fournisseur](../../user/fx/detail/provider.md)). Sinon, le planificateur diffère la paire, comme il le fait pour un actif. |

---

## 💤 En mémoire {: #provider-pauses-memory }

- **Chaque processus serveur conserve ses propres pauses en mémoire.** Un redémarrage les oublie, un déploiement compris. Avec plusieurs processus serveur (`--workers N`), chacun apprend une pause à partir d'un refus qui lui est propre ; l'image Docker n'en exécute qu'un.

---

## 📋 Dans le journal {: #provider-pauses-log }

| Niveau | Le journal indique | Quand |
| --- | --- | --- |
| ⚠️ `warning` | `Provider refused for too many requests: paused`, avec `domain` (`asset` ou `fx`), `provider`, `scope` (le site, avec le CSS Scraper), `wait_s`, le nombre de secondes de pause à venir, et `retry_after`, l'attente demandée par le fournisseur, s'il y en a une | Un fournisseur a refusé une requête |
| ℹ️ `info` | `Provider answering again after a pause`, avec `refusals`, les refus consécutifs qui l'ont précédé | La première réponse après une pause |
| ❌ `error` | `Provider pause settings cannot be used: the defaults apply`, avec `variable`, `code` (`PROVIDER_COOLDOWN_BASE_INVALID` ou `PROVIDER_COOLDOWN_MAX_INVALID`) et `reason` | L'une des deux variables a une valeur inutilisable : une fois par processus serveur, la première fois que LibreFolio s'apprête à appeler un fournisseur |

Au niveau `DEBUG`, `Provider call skipped: paused after too many requests`, avec `wait_s`, marque chaque requête qu'une pause a empêchée d'être envoyée. Les lignes du planificateur, `Scheduler: current-price refresh` et `Scheduler: history sync`, donnent les éléments différés dans `deferred`, avec `retry_at`.
