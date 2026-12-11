# 🩹 Corrections post-migration {: #post-migration-fixes }

Juste après les migrations, chaque démarrage exécute les **corrections post-migration** : des réparations qu’une migration ne peut pas effectuer. Habituellement, il n’y a rien à faire. Dans le journal (la sortie du serveur, également enregistrée dans `logs/`), vous pouvez lire :

| Ligne de journal | Signification |
| --- | --- |
| ✅ `Post-migration fixes applied and verified` | Une réparation a été effectuée. Sur une grande base de données, ce démarrage est plus lent, une fois. |
| ⚠️ `Post-migration fix failed` | Base de données laissée en l’état, serveur démarré normalement. L’avertissement donne l’erreur et la copie de la base de données conservée à côté de l’originale jusqu’à ce que vous la supprimiez (`app.db.pre-autoincrement-20261008T101500Z.bak`). La correction est retentée au démarrage suivant. |
| 🩺 `Post-migration fixes skipped` | La copie n’a pas pu être effectuée, ou la base de données échoue au contrôle d’intégrité de SQLite. Rien n’a changé. |
| 🔗 `Foreign key violations already in the database, left as they are` | La base de données contient des références à des lignes qui n’existent plus, listées dans l’avertissement. Les corrections les laissent en l’état et s’exécutent quand même : une correction échoue uniquement sur une référence rompue qu’elle ajouterait elle-même. |

Le fichier vide `app.db.post-migration.lock`, à côté de la base de données, fait que les exécutions se relaient lorsque plusieurs workers démarrent ensemble : laissez-le en place.

Les corrections :

- **`autoincrement`** : lorsqu’un utilisateur, un courtier, un actif, une transaction, une route de conversion FX ou un événement d’actif est supprimé, son id n’est plus jamais réattribué. Pendant la conversion, la correction supprime les dossiers de rapports des courtiers qui n’existent plus, afin qu’un nouveau courtier n’en hérite pas.
- **`orphan_pair_halves`**, une fois : répare les transferts qu’une suppression de courtier a laissés sans leur autre moitié sur les courtiers restants.
    - 📈 Titres reçus du courtier supprimé → position d’ouverture au coût du transfert, à partir de la date du transfert. Le capital de ce courtier les compte à ce coût, et non à leur valeur de marché à l’arrivée, de sorte que son gain inclut aussi ce qu’ils ont gagné avant le transfert.

        Sans coût enregistré, ils restent sans coût et l’application signale une acquisition sans valeur d’achat : saisissez le coût dans la transaction.
    - 💶 Virements avec le courtier supprimé → dépôts ou retraits : le capital et le gain ne changent pas.
    - 📤 Titres envoyés **au** courtier supprimé : juste après les corrections, lors du même démarrage, chaque transfert devient un ajustement qui retire les titres du courtier émetteur, sans valeur : seule la quantité diminue, et le coût est comptabilisé comme une perte réalisée sur ce courtier.

        Une ligne de journal par transfert (`Lone transfer leg converted to an ADJUSTMENT-out without a value`). Si la base de données échoue au contrôle rapide de SQLite, ces transferts restent en l’état (`Lone transfer legs left as they are: the database failed its quick check`).

        Si l’étape entière échoue (`Lone transfer legs could not be converted; starting normally`), rien n’est modifié et le serveur démarre quand même.
- **`event_types`**, une fois : répare les événements d’actif dont le type n’est pas connu de LibreFolio, comme `dividend` ou `dividendo` saisis à la main dans un CSV. Jusqu’à présent, un tel événement faisait échouer le chargement de toute la liste des événements de l’actif, si bien qu’aucun n’était affiché.
    - ✅ Un type qui ne diffère que par la casse ou les espaces (`dividend`, ` Split `) est corrigé.
    - 🗑️ Un événement dont le type reste inconnu est supprimé. Une transaction liée est conservée, sans son événement : reliez-la à nouveau au bon événement si nécessaire.

??? tip "⌨️ Exécuter les corrections à la main — pour les prévisualiser ou réessayer une correction échouée"

    **Sur l’hôte**, dans le terminal du serveur, dossier LibreFolio, **avec le serveur arrêté** (le script ne le vérifie pas). Dans Docker : [Corrections post-migration avec le serveur arrêté](../docker_advanced/post_migration.md#post-migration-fixes).

    ```bash
    # Prévisualisation : signaler ce qui serait corrigé, ne rien changer
    pipenv run python -m backend.app.db.post_migration --dry-run

    # Appliquer les corrections
    pipenv run python -m backend.app.db.post_migration
    ```

    Le script affiche chaque correction comme `clean` (rien à faire), `would_apply` (exécution à blanc), `applied` ou `failed`, avec les dossiers de courtiers orphelins, une copie conservée et toute erreur, puis une ligne pour chaque transfert de titres envoyé à un courtier supprimé (`Lone transfer leg …`) ; il quitte avec le code de sortie `1` lorsqu’une opération a échoué.

    `--db PATH` et `--data-dir PATH` le pointent vers une autre base de données ou un autre répertoire de données.

    Pour voir ce que `orphan_pair_halves` fera sur votre base de données, exécutez `--dry-run` avant le premier démarrage de la nouvelle version : il affiche `Fix orphan_pair_halves: would_apply` lorsqu’il y a quelque chose à réparer.

    Un avertissement liste les transactions par id, regroupées par conversion (`TRANSFER->ADJUSTMENT`), avec celles qui resteront sans coût et les transferts de titres envoyés à un courtier supprimé ; ces transferts reçoivent une ligne chacun après les corrections (`would become an ADJUSTMENT-out without a value`).

    Le script affiche sur la console ce que le serveur écrirait dans le journal : l’avertissement et, lors d’une exécution réelle, une ligne par transaction modifiée (avec `LOG_LEVEL` à `INFO`, la valeur par défaut). Il n’écrit aucun fichier de journal : conservez sa sortie si vous voulez garder une trace de la réparation.

🔗 Fonctionnement interne des corrections : [Schéma de la base de données — Corrections post-migration](../../developer/architecture/database/post_migration.md#post-migration-fixes).
