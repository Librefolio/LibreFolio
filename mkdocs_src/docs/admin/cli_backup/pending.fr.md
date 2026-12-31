# ⏳ Suivre ou annuler une restauration {: #backup-pending }

**Où : terminal du serveur, dossier LibreFolio** (Docker : [dans le conteneur](docker.md#backup-docker)) ; `--recover previous` uniquement avec LibreFolio arrêté.

```bash
# The restore waiting for the next start, or the last one
pipenv run ./dev.py backup pending

# Drop the restore waiting, and its checked copy (the same as --recover cancel)
pipenv run ./dev.py backup pending --cancel

# Let the restore waiting delete the kept backups it needs, and restart LibreFolio
pipenv run ./dev.py backup pending --allow-removing-backups

# When the state of the restore cannot be read: set it aside (LibreFolio stopped)
pipenv run ./dev.py backup pending --recover previous

# On a managed instance, when nobody can be taken for the owner: create their account
pipenv run ./dev.py backup pending --recover new_owner

# For a script: the state as one JSON line, and the same actions with fixed exit codes
pipenv run ./dev.py backup pending --json
pipenv run ./dev.py backup pending --recover cancel --json
```

Résultat : sans options, `backup pending` ne change rien et sort avec `0`, sauf lorsqu’elle ne peut pas lire l’état de la restauration ([Un état de restauration illisible](#backup-pending-unreadable)). Elle affiche l’une de ces lignes :

| Elle affiche | Ce que cela signifie |
| --- | --- |
| `ℹ️ No restore waits for the next start` | Aucune restauration confirmée, ou la dernière annulée |
| `⏳ A restore waits for the next start of the server`, puis `backup made by LibreFolio <version> on <date> UTC; confirmed by <who> on <date> UTC` | Confirmée, pas encore appliquée. `<who>` vaut `cli` pour cette commande, sinon le nom d’utilisateur de l’administrateur qui l’a confirmée |
| `⏳ A restore is being applied by the server` | Un démarrage l’a appliquée et ne l’a pas encore terminée. Si ce processus s’est terminé anormalement, le suivant remet les données en place |
| `⛔ A restore made by an earlier version stopped half way, and this version does not start on it` | Démarrez une fois la version que vous utilisiez avant, puis mettez à jour à nouveau ([code de sortie 78](../configuration_security/shutdown.md#exit-78)) |
| `✅ The last restore was applied on <date> UTC: backup made by LibreFolio <version> on <date> UTC` | Terminée |
| `⚠️ The last restore was rolled back on <date> UTC, the data is as it was before: <reason> (<code>)` | Annulée, pour la raison indiquée dans le tableau ci-dessous |
| `   The data of before was put back from the safety backup the start made before the restore` | Sous la ligne ci-dessus, lorsque les données sont revenues de la sauvegarde de sécurité |
| `✅ The restore before it was applied on <date> UTC: backup made by LibreFolio <version> on <date> UTC` | Sur une instance gérée, sous une restauration annulée : la précédente redevient la dernière, car le titulaire n’avait pas encore de compte. La ligne sur le compte du titulaire suit |
| `⚠️ LibreFolio serves no data meanwhile: the owner has no account in the data of now` | Sur une instance gérée, sous une restauration confirmée alors que le titulaire n’avait pas de compte : l’instance reste fermée en attendant. Les lignes en dessous disent quoi faire |
| `⚠️ The last restore cancelled itself: the data is as it was, and no backup was deleted (allowed_backups_not_enough)` | Les sauvegardes que vous avez accepté de supprimer ne suffisaient pas : les lignes ci-dessous disent combien d’espace libérer avant de restaurer à nouveau |
| `⚠️ The last restore cancelled itself: the data is as it was (allowed_backups_not_enough)`, avec une liste | Les sauvegardes de la liste n’ont pas pu être supprimées, par exemple à cause de leurs permissions : supprimez-les vous-même, ou libérez l’espace que nomment les lignes, puis restaurez à nouveau |

Lorsqu’un démarrage a trouvé une restauration en attente sans l’appliquer, une ligne de plus en explique la raison, et la restauration continue d’attendre, au plus 24 heures à partir de sa confirmation :

- `⚠️ At the last start a backup was running: the next start applies it (backup_running)` : une sauvegarde était en cours au démarrage, par exemple un `backup create` depuis la ligne de commande.
- `⚠️ It was confirmed for another data directory (<path>): this one does not apply it (other_data_directory)` : le serveur a trouvé son répertoire de données sous un autre chemin que celui de la confirmation, par exemple une copie du répertoire de données. Annulez-la avec `--cancel`, puis lancez `backup restore` là où s’exécute le serveur.
- `⚠️ At the last start another server process was serving the data directory: restart the whole server to apply it (server_running)` : un worker a redémarré pendant que les autres servaient (`--workers`), ou un autre serveur sur le même répertoire de données. Redémarrez tout le serveur.
- `⚠️ The hosting provider blocked this instance: the restore waits until it is unblocked (instance_blocked)` : l’instance est bloquée par son hébergeur. La ligne s’affiche aussi lorsque le blocage est constaté par la commande elle-même, pas seulement au dernier démarrage.
- Une ligne qui se termine par `(no_space)` : le disque n’avait pas la place pour la [sauvegarde de sécurité](restore.md#restore-next-start). La commande la mesure à nouveau et dit quoi faire maintenant : [Pas de place pour la sauvegarde de sécurité](#pending-no-space).
- Sur une instance gérée, après une restauration, le compte du titulaire a sa propre ligne :
    - `✉️ The owner's account is set: a link to choose its password went to the owner's address`.
    - `🔑 The owner's account is set: it kept the password of the backup, checked when the restore was confirmed` : le titulaire [l’a saisi dans l’application](../backup_restore/restore_app.md#restore-owner).
    - `🔑 The owner's account kept its password and its open sessions (restore from the hosting panel)`.
    - `⏳ The owner's account is set at the next start of the server` : les données sont restaurées, le compte n’est pas encore configuré, par exemple après `--recover owner` pendant que le serveur fonctionne. Redémarrez le serveur.
    - Lorsque l’e-mail du lien n’a pas pu partir, `⚠️ The owner's account is set, but no email could be sent` : réparez l’e-mail, puis lancez [`user owner-link`](../users/command_line/owner_link.md#owner-link).
    - En cas d’échec, `❌ The owner's account could not be set (<cause>)` : `backup pending --recover owner` réessaie, avec le compte qui a l’adresse du titulaire si celui choisi n’existe plus ; [`user reassign-owner`](../users/command_line/reassign_owner.md#reassign-owner) donne plutôt l’instance à un autre compte.
    - Lorsqu’aucun compte ne peut être repris pour le titulaire, `backup pending` le dit et nomme deux commandes : [Un compte pour le titulaire](#pending-new-owner).
    - Lorsqu’on ne peut pas non plus en créer un, par exemple parce que `LIBREFOLIO_ADMIN_EMAIL` n’est pas définie, `⚠️ No owner was assigned at the restore` indique d’en nommer un avec `./dev.py user reassign-owner <username>`.

| Code | `<reason>` | Que faire |
| --- | --- | --- |
| `first_start_failed` | `the first start after it did not complete` | Le journal de ce démarrage en donne la cause |
| `swap_interrupted` | `the start that applied it was interrupted` | Rien : un démarrage s’est arrêté pendant qu’il remplaçait les données, et le suivant les a remises en place depuis la sauvegarde de sécurité |
| `swap_failed` | `its safety backup could not be made, or its folders could not be put in place` | La sauvegarde de sécurité n’a pas pu être faite, ou un dossier n’a pas été mis en place. Faites des quatre dossiers de vrais dossiers du répertoire de données, ni liens ni montages séparés, avec uniquement des fichiers de LibreFolio ; le journal de ce démarrage en donne la cause |
| `stage_missing` | `its checked copy was gone` | La copie dans le [dossier de travail](../filesystem.md#work-folder) a été supprimée ou modifiée, par exemple par un conteneur recréé : vérifiez de nouveau l’archive |
| `stage_expired` | `it expired 24 hours after its confirmation, before any start applied it, and the data was not touched` | Relancez `backup restore` |

`allowed_backups_not_enough` a ses propres lignes, dans le tableau ci-dessus.

Un retour arrière supprime aussi les données restaurées, la copie et la sauvegarde de sécurité : pour réessayer, relancez `backup restore`. Si même le retour aux anciennes données échoue (disque, permissions, une sauvegarde de sécurité modifiée sur le disque), LibreFolio ne démarre pas : le journal contient `The data could not be put back from the safety backup, and LibreFolio does not start on it`, et chaque démarrage réessaie.

---

## 💽 Pas de place pour la sauvegarde de sécurité {: #pending-no-space }

| Elle affiche | Que faire |
| --- | --- |
| `⚠️ No room for the safety backup, unless these 4 backups are deleted (no_space)`, avec leur liste | Copiez ailleurs celles dont vous avez besoin, puis lancez `backup pending --allow-removing-backups`. Ou libérez autrement l’espace qu’elle nomme, et redémarrez LibreFolio |
| `⚠️ No room for the safety backup: 210.4 MB are missing (no_space)` | Même la suppression des sauvegardes ne suffirait pas : libérez autant sur le disque des données, puis redémarrez LibreFolio |
| `⚠️ The next start may delete these 4 backups, as allowed (no_space)`, avec leur liste | Redémarrez LibreFolio |
| `⚠️ The backups you allowed are no longer enough: 210.4 MB are missing (no_space)` | Libérez autant avant de redémarrer : sinon la restauration s’annule d’elle-même |
| `ℹ️ There is room for the safety backup now; at the last start there was not (no_space)` | Redémarrez LibreFolio |

---

## ⚙️ Options {: #pending-options }

### `--allow-removing-backups` {: #pending-allow }

Permet à la restauration en attente de supprimer les sauvegardes que liste `backup pending`, si sa sauvegarde de sécurité a besoin de leur place, puis redémarre LibreFolio aussitôt, pour tout le monde. Elle ne demande rien : lisez d’abord la liste.

- La commande suit la restauration jusqu’à sa fin, avec les [codes de sortie de `backup restore`](restore.md#restore-outcomes).
- Lorsqu’elle ne peut rien autoriser, elle dit pourquoi et sort avec `1` ; rien ne redémarre. C’est le cas d’une restauration confirmée par un panneau d’hébergement (`backups_not_removable`), ou de sauvegardes qui ne suffiraient pas (`no_space`).
- Lorsque la restauration n’a besoin d’aucune d’elles, rien n’est autorisé : code de sortie `0`, et vous redémarrez LibreFolio.

**Valeur par défaut** : désactivé.

### `--cancel` {: #pending-cancel }

Annule la restauration en attente, avec sa copie : [ci-dessous](#backup-pending-unreadable).

**Valeur par défaut** : désactivé : la commande n’affiche que l’état.

### `--json` {: #pending-json }

L’état sous forme d’une ligne JSON, pour les scripts : [Pour les scripts](pending_scripts.md#backup-pending-json).

**Valeur par défaut** : désactivé : des lignes pour une personne.

### `--recover CHOICE` {: #pending-recover }

`previous`, `cancel`, `owner` ou `new_owner`, avec des codes de sortie fixes : [Pour les scripts](pending_scripts.md#backup-pending-json).

**Valeur par défaut** : aucune.

### `--yes` {: #pending-yes }

Uniquement avec `--recover new_owner` : crée le compte sans demander. Nécessaire avec `--json`, et là où il n’y a pas de terminal pour poser la question.

**Valeur par défaut** : désactivée : la commande affiche le compte et demande.

---

## 👤 Un compte pour le titulaire {: #pending-new-owner }

Sur une instance gérée, une sauvegarde restaurée peut n’avoir personne à reprendre pour le titulaire : le compte choisi lors de la restauration n’existe plus, et aucun autre n’a l’adresse de `LIBREFOLIO_ADMIN_EMAIL`. `backup pending` nomme alors deux commandes :

- [`user reassign-owner`](../users/command_line/reassign_owner.md#reassign-owner), lorsque l’un des comptes est celui du titulaire sous une autre adresse : il garde ses portefeuilles ;
- `backup pending --recover new_owner`, sinon : elle crée un compte sans portefeuille.

1. Exécutez `pipenv run ./dev.py backup pending --recover new_owner`. Elle affiche le nom d’utilisateur et l’adresse du compte, et ne change encore rien.
2. Vérifiez l’adresse : quiconque lit cette boîte devient administrateur et peut accéder à tous les portefeuilles de cette instance.
3. Saisissez `create`. Toute autre réponse ne change rien.
4. Si LibreFolio était fermé, redémarrez-le aussitôt : ce n’est qu’alors que le lien s’ouvre.
5. Le titulaire ouvre le lien reçu par e-mail et choisit un mot de passe. Le lien fonctionne pendant 30 minutes.

Le nom d’utilisateur est celui de `LIBREFOLIO_ADMIN_USERNAME`, avec un numéro à la fin lorsqu’il est déjà pris. Les autres comptes, leurs sessions et leurs portefeuilles restent tels quels. `LIBREFOLIO_MAX_USERS` compte le nouveau compte, mais ne l’empêche pas : au-delà de la limite, le titulaire [choisit qui garde l’accès](../configuration_accounts/user_limit.md#user-limit-over).

!!! warning "C’est irréversible"

    À partir de là, la restauration ne peut plus être annulée : le nouveau compte ne disparaît qu’avec une autre restauration.

??? info "Le lien a expiré, ou n’est jamais arrivé"

    Le titulaire utilise **Mot de passe oublié ?** sur la page de connexion. Ou bien [`user owner-link`](../users/command_line/owner_link.md#owner-link) envoie un lien qui fonctionne pendant 7 jours.

---

## 🧩 Un état de restauration illisible {: #backup-pending-unreadable }

```mermaid
flowchart LR
    U["État illisible"] --> Q{"raison"}
    Q -- io --> P["Rendre .restore/<br/>à l'utilisateur de LibreFolio"]
    P --> A["backup pending<br/>à nouveau"]
    Q -- not_a_file<br/>invalid --> S["Arrêter LibreFolio"]
    S --> R["--recover previous"]
    R --> N["Démarrer LibreFolio,<br/>ou restaurer à nouveau"]
```

Un problème de permissions se corrige sur place : la restauration est peut-être encore bonne. Tout le reste signifie que LibreFolio ne peut pas se fier à l’état : vous le mettez alors de côté.

L’état de la restauration, `.restore/restore.json`, peut devenir illisible : propriétaire ou permissions modifiés, une erreur de disque, un lien ou un dossier à sa place, un contenu que LibreFolio n’a pas écrit. Une restauration peut s’être arrêtée à mi-chemin, et LibreFolio ne sait pas quelles données il détient. `backup pending` le signale, avec ce qu’il faut faire, et sort avec `1`.

**`io` : le système de fichiers le refuse.** La commande nomme le fichier, son propriétaire et celui qu’il doit avoir, et affiche la commande qui redonne `.restore/` :

```text
❌ The state of the restore cannot be read (restore_state_unreadable: io)
   Why: Permission denied.
   A restore may have stopped half way: LibreFolio serves no data until you choose.

   This file belongs to root; it must belong to librefolio:
      /app/backend/data/prod-docker/.restore/restore.json

👉 Give .restore/ back to the user that runs LibreFolio, as root:
      chown -R librefolio /app/backend/data/prod-docker/.restore && chmod -R u+rwX /app/backend/data/prod-docker/.restore
   Then look again:
      ./dev.py backup pending
   If nothing changes, the disk may be failing: read the system's log
```

Redémarrez ensuite LibreFolio : une restauration qui attendait est appliquée.

**`not_a_file`, `invalid` : l’état est endommagé.** Mettez-le de côté :

```text
❌ The state of the restore cannot be read (restore_state_unreadable: invalid)
   Why: it holds no state this LibreFolio reads.
   A restore may have stopped half way: LibreFolio serves no data until you choose.

   Nothing is removed while the state cannot be read:
     • checked copies: 1

👉 Stop LibreFolio, then set the state aside (no data moves):
      ./dev.py backup pending --recover previous
   Then start LibreFolio as it was, or restore another backup
```

Tant que l’état ne peut pas être lu, aucune copie vérifiée n’est supprimée, ni par le nettoyage du serveur ni par Paramètres › Administration › Sauvegarde, et aucune restauration ne peut être confirmée.

**`--recover previous`**, avec LibreFolio arrêté, ne fait que mettre l’état de côté : aucune donnée n’est déplacée. LibreFolio sert alors à nouveau les données, et une autre restauration peut être confirmée.

!!! warning "Une restauration arrêtée pendant qu’elle remplaçait les données"

    Les dossiers peuvent alors venir en partie de la sauvegarde et en partie d’avant. Les données d’avant sont dans la sauvegarde de sécurité, **Avant une restauration** dans les [sauvegardes sur le serveur](../backup_restore/kept.md#kept-backups) (`pre-restore` dans le nom de son dossier), et `backup pending` nomme son dossier. Après `--recover previous`, restaurez-la avec `backup restore` avant de démarrer LibreFolio. Elle n’est jamais supprimée entre-temps.

- 🔍 L’état illisible est conservé sous `.restore/restore.json.unreadable-<date>` pour inspection, et n’est plus jamais lu.
- ▶️ Démarrez ensuite LibreFolio sur les données telles qu’elles sont, ou restaurez de nouveau une sauvegarde avec `backup restore`.
- ⛔ Avec LibreFolio en cours d’exécution, elle s’arrête avec `(restore_in_use)`, code de sortie `5` ; sans état de restauration, avec `(restore_nothing_to_recover)`, code de sortie `3` ; avec un état lisible, avec `(choice_not_valid)`, code de sortie `4` ([Pour les scripts](pending_scripts.md#backup-pending-json)).
- 🕰️ Avec des données qu’une version antérieure a laissées dans `.restore/previous/`, elle ne touche à rien et s’arrête avec `(restore_apply_failed)`, code de sortie `5` : lancez-la avec [la version que vous utilisiez avant](../configuration_security/shutdown.md#exit-78).
- 🔁 Lancée deux fois, la seconde exécution ne change rien.

**`--cancel`**, identique à `--recover cancel` mais avec les codes de sortie ci-dessous, annule la restauration en attente avec sa copie vérifiée, quel que soit celui qui l’a confirmée :

| Résultat | Elle affiche | Sortie |
| --- | --- | --- |
| Annulée | `✅ The restore waiting for the next start was dropped, with its copy: the data stays as it is` | `0` |
| Annulée, copie non supprimée (permissions, disque) | `✅ The restore waiting for the next start was dropped: the data stays as it is` et `⚠️ Its checked copy could not be removed: it goes when its check expires` | `0` |
| Non annulable, à cause d’une erreur de système de fichiers avant (le verrou, ou la suppression de l’état) | `❌ The restore could not be cancelled: <reason>. It still waits for the next start (restore_cancel_failed)` | `1` |
| État illisible | La ligne `restore_state_unreadable` de `backup pending` | `1` |
| Aucune restauration en attente, ou une déjà en cours d’application | `❌ No restore waits for the next start: nothing to cancel (restore_not_pending)` | `1` |

Lorsque la copie n’est pas supprimée, LibreFolio réessaie à son premier démarrage une fois que le contrôle a 24 heures. En cas d’erreur, le journal ci-dessus contient `The copy of a cancelled restore could not be removed: it goes when its check expires` ; une copie laissée sans erreur, par exemple avec un dossier en lecture seule, n’en a pas.
