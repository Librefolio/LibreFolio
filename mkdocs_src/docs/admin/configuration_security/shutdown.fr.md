# ⏹️ Arrêter le serveur {: #shutdown }

Lorsqu'on lui demande de s'arrêter, le serveur doit le faire dans le **budget d'arrêt** : 8 secondes sauf si vous le
modifiez, comptées à partir du signal (SIGTERM venant de `docker stop`, `docker compose down` ou d'un redémarrage ;
SIGINT venant de Ctrl+C).

**Où :** dans le **fichier `.env`**.

## `LIBREFOLIO_SHUTDOWN_TIMEOUT_SECONDS` {: #librefolio-shutdown-timeout-seconds }

Le budget d'arrêt, en secondes. Augmentez-le en même temps que le délai du conteneur lui-même (avertissement ci-dessous).

**Valeur par défaut**: `8`.

Un nombre entier de `2` à `600`, ou `0` pour aucune limite. Une valeur inutilisable n'empêche pas le serveur de démarrer, contrairement aux
[options principales](../configuration/index.md#main-options) : le journal indique
`Shutdown budget setting cannot be used: the default applies`, et le budget reste à 8 secondes.

## `UVICORN_TIMEOUT_GRACEFUL_SHUTDOWN` {: #uvicorn-timeout-graceful-shutdown }

Combien de secondes uvicorn, le serveur web, attend les requêtes en cours.

**Valeur par défaut**: 3/8 du budget : `3` avec le budget par défaut.

L'image Docker et `./dev.py server` le calculent à partir du budget. Une valeur de votre cru l'emporte : gardez-la inférieure au budget, qui compte toujours pour l'arrêt complet.

## ⏱️ Comment le budget est consommé {: #budget }

Dans cet ordre :

1. **Les requêtes en cours** : le serveur web n'en accepte plus de nouvelles et accorde à celles déjà en cours 3/8 du
   budget, 3 secondes par défaut. Il annule ensuite celles qui sont encore en cours, comme un long import de courtier :
   ce qu'elles n'avaient pas encore enregistré revient à l'état précédent (rollback), et elles sont répétées une fois
   LibreFolio revenu.
   Un plan des Outils en cours de calcul n'attend pas : il se termine tout de suite, au signal. La page garde le plan
   qu'elle affiche déjà, ou indique que le service n'est pas disponible et propose de réessayer.
2. **Le travail propre au serveur** : les synchronisations planifiées, les processus worker, les caches… s'arrêtent les
   uns après les autres, chacun dans le temps restant. La dernière étape termine les processus enfants encore en cours
   (imports de courtiers, simulations de risque, Outils) : aucun ne survit au serveur.
3. **Budget épuisé** : si quelque chose retient encore le serveur, il se termine quand même avec le [code de sortie 75](#exit-status), et
   le journal indique ce qui était encore en cours : `Shutdown budget exhausted: ending the process`.

!!! warning "🐳 Accordez au conteneur plus de temps que le budget"

    Docker accorde 10 secondes à un conteneur pour s'arrêter, puis le tue : le budget par défaut de 8 secondes convient.
    Si vous augmentez `LIBREFOLIO_SHUTDOWN_TIMEOUT_SECONDS`, accordez au conteneur au moins 2 secondes de plus, sinon
    Docker tue le serveur au bout de 10 secondes, quel que soit son budget.

    **Dans `docker-compose.yml`**, sur le service `librefolio`, laissez le reste tel quel et ajoutez :

    ```yaml
    services:
      librefolio:
        stop_grace_period: 32s  # for LIBREFOLIO_SHUTDOWN_TIMEOUT_SECONDS=30
    ```

    Exécutez ensuite `docker compose up -d`.

`./dev.py server` conserve cette marge de lui-même : après un Ctrl+C, il attend jusqu'au budget plus 2 secondes, puis
termine le serveur ([Démarrer le serveur](../cli_tools/server.md#start-the-server)).

## 🚦 Code de sortie {: #exit-status }

Le code avec lequel se termine le processus du serveur, ou son conteneur.
`docker inspect -f '{{.State.ExitCode}}' librefolio` l'affiche.

| Code de sortie | Ce qui s'est passé |
| --- | --- |
| `143` | Arrêté à temps par SIGTERM : `docker stop`, `docker compose down` |
| `130` | Arrêté à temps par SIGINT : Ctrl+C |
| `0` | Arrêté avec plusieurs processus serveur (`--workers`) |
| `75` | Le budget d'arrêt est épuisé, lors d'un arrêt ou du redémarrage qui applique une restauration. Rien n'est cassé : redémarrez-le |
| `78` | Le serveur n'a pas démarré, et n'a rien changé : [une version antérieure a laissé une restauration à mi-chemin](#exit-78). Le redémarrer donne la même réponse |
| `3`, `1` | Le serveur n'a pas pu démarrer : le journal dit pourquoi |
| `137` | Tué : le conteneur avait moins de temps que le budget, ou la mémoire a manqué |

??? info "78 : une restauration qu'une version antérieure a laissée à mi-chemin"

    <span id="exit-78"></span>LibreFolio a été mis à jour pendant qu'une restauration était appliquée. Seule la version qui a commencé la restauration peut la terminer, la nouvelle s'arrête donc avant d'ouvrir le port ou de toucher aux données. Le journal du conteneur indique de quel cas il s'agit :

    | Le message dit | Que faire |
    | --- | --- |
    | *A restore made by an earlier version stopped half way* | 1. Démarrez une fois la version que vous utilisiez avant : elle remet les données en ordre.<br>2. Mettez à jour à nouveau |
    | *The state of a restore cannot be read …, and … holds data that an earlier version set aside* | 1. Revenez à la version que vous utilisiez avant, et laissez LibreFolio arrêté.<br>2. Exécutez sa commande [`backup pending --recover previous`](../cli_backup/pending.md#backup-pending-unreadable).<br>3. Démarrez-la une fois, puis mettez à jour à nouveau |
    | *… nor can …, which may hold data that an earlier version set aside* | Redonnez le dossier `.restore/` des données à l'utilisateur qui exécute LibreFolio, puis redémarrez |

    Avec `restart: unless-stopped`, Docker continue de relancer le conteneur : arrêtez-le avec `docker compose stop` pendant que vous travaillez.

??? info "Avec plusieurs processus serveur"

    Chaque processus a son propre budget. Celui qui l'épuise est terminé seul : le serveur s'arrête quand même avec `0`,
    et seul le journal indique `Shutdown budget exhausted: ending the process`.
