# ♻️ Restaurer une archive {: #backup-restore }

**Où : là où s’exécute le serveur** — terminal du serveur, dossier LibreFolio ; avec Docker [dans le conteneur](docker.md#backup-docker). La restauration est enregistrée pour le chemin du répertoire de données : un serveur qui trouve son répertoire de données sous un autre chemin ne l’applique pas.

1. **Lancez la commande.**

    ```bash
    # Vérifiez l’archive sur une copie, puis redémarrez LibreFolio pour la restaurer
    pipenv run ./dev.py backup restore /mnt/nas/librefolio/librefolio-backup-20261015-121500.zip
    ```

    Résultat : le même contrôle sur une copie et le même rapport que [Essayer une restauration sur une copie](dry_run.md#backup-restore-dry-run) ; si l’archive peut être restaurée, la question :

    ```text
       Type "restore" to restore this archive now (LibreFolio, if it runs, restarts for everybody):
    ```

2. **Tapez `restore`**, en minuscules ; les espaces autour ne comptent pas. Tout autre chose, y compris `Restore` ou une ligne vide, se termine par `Nothing restored: the copy was removed.` et le code de sortie `1`. Lorsque des sauvegardes conservées sur le serveur peuvent être supprimées, la commande demande d’abord [le mot `delete`](#restore-allow).

    Résultat : LibreFolio redémarre et applique la restauration, et la commande attend l’issue, cinq minutes au plus.

    ```text
    ✅ The restore is confirmed: LibreFolio restarts now to apply it, and every session ends.
       … waiting for the server to stop
       … the server is starting again
    ✅ The restore was applied
       Sign in with an administrator of the backup.
    ```

3. **Connectez-vous** avec un administrateur de la sauvegarde.

!!! warning "Tout le monde est arrêté le temps du redémarrage"

    De la confirmation à la fin de la restauration, personne ne peut utiliser LibreFolio, et ce qui a été saisi après la sauvegarde est remplacé. Choisissez le moment avant de taper `restore`, ou avant de planifier un script avec `--yes`.

---

## 🏁 Comment elle se termine {: #restore-outcomes }

Le dernier message dit comment la restauration s’est terminée, et le code de sortie le dit à un script :

| La commande dit | Code de sortie | Que faire |
| --- | --- | --- |
| `✅ The restore was applied` | `0` | Connectez-vous avec un administrateur de la sauvegarde |
| `⚠️ The restore was rolled back …`, avec la raison | `1` | Les données sont comme avant : [les raisons](pending.md#backup-pending) |
| `⚠️ The restore cancelled itself …`, `(allowed_backups_not_enough)` | `1` | Les sauvegardes que vous avez accepté de supprimer ne suffisaient pas, ou l’une d’elles n’a pas pu être supprimée : faites ce que dit la commande, puis restaurez à nouveau |
| `❌ The start that applied the restore did not complete, and nothing started LibreFolio again` | `1` | Démarrez LibreFolio : ce démarrage remet les données d’avant |
| `⚠️ The restore was cancelled meanwhile` | `1` | Rien : un administrateur l’a annulée, et les données restent telles quelles |
| `❌ Nothing restarted: the server does not see the checked copy (copy_missing)`, ou `knows this data directory by another path (other_data_directory)` | `1` | Rien n’a redémarré. Lancez la commande là où s’exécute le serveur, dans le même conteneur |
| `✅ The restore waits for the next start of the server, which is not running` | `0` | Démarrez LibreFolio dans les 24 heures |
| `⚠️ The server stopped and nothing started it again` | `6` | Démarrez LibreFolio dans les 24 heures |
| `⚠️ The server did not answer`, ou `could not be asked to restart` | `6` | Redémarrez tout le serveur dans les 24 heures |
| `⏳ A restore waits for the next start of the server`, avec une raison | `6` | Le démarrage n’a pas pu l’appliquer : [pourquoi elle attend](pending.md#backup-pending) |
| `⚠️ The hosting provider blocked this instance`, `(instance_blocked)` | `0` | Rien n’a redémarré : la restauration attend que l’instance soit débloquée |
| `⏳ Not applied yet` ou `⏳ Still being applied`, après cinq minutes | `6` | Suivez-la avec `backup pending` |

Dans un script, `6` signifie confirmée mais pas encore appliquée : ne restaurez pas à nouveau, consultez `backup pending --json`. Si LibreFolio est arrêté ou bloqué quand vous confirmez, le code est `0`.

Tant qu’aucun démarrage ne l’applique, une restauration ne change rien : la copie vérifiée attend dans le [dossier de travail](../filesystem.md#work-folder), `jobs/stage-<id>/`, et `backup pending --cancel` la supprime. Pour redémarrer tout le serveur vous-même : `docker compose restart librefolio`, ou arrêtez-le et [redémarrez-le](../cli_tools/server.md#start-the-server).

!!! warning "Un redémarrage qui vide le dossier de travail fait perdre la copie"

    Un conteneur recréé (`docker compose down`, un `up -d` après une mise à jour) ou un redémarrage de la machine avec le dossier de travail en RAM supprime la copie vérifiée : le démarrage laisse les données telles quelles et enregistre le retour arrière avec `stage_missing`. Relancez `backup restore`.

??? info "Administrateurs qui se connectent uniquement avec le fournisseur"

    Ils n'ont pas de mot de passe : après la restauration, ils entrent par le [fournisseur](../configuration_accounts/sso.md#sso), si ce LibreFolio utilise le même que la sauvegarde. Sinon, créez un lien pour l'un d'eux sur le serveur, avec [`user reset-link`](../users/command_line/reset_link.md#reset-link).

??? info "Le propriétaire d'une instance gérée"

    Le mot de passe de l'époque et les associations avec le [fournisseur](../configuration_accounts/sso.md#sso) du compte du propriétaire ne sont plus valables. Le propriétaire choisit un nouveau mot de passe depuis le lien envoyé à l'adresse de `LIBREFOLIO_ADMIN_EMAIL`. Si l'e-mail n'est pas parti, envoyez un nouveau lien avec [`user owner-link`](../users/command_line/owner_link.md#owner-link).

    Pour garder le mot de passe de l'époque, le propriétaire restaure [depuis l'application](../backup_restore/restore_app.md#restore-owner) et l'y saisit.

---

## ⚙️ Options {: #restore-options }

### `--dry-run` {: #restore-dry-run }

Le contrôle uniquement, et l’instance reste telle quelle : [Essayer une restauration sur une copie](dry_run.md#backup-restore-dry-run).

**Valeur par défaut** : désactivé, la restauration elle-même.

### `--yes`, `-y` {: #restore-yes }

Confirme sans demander, et LibreFolio redémarre aussitôt, dans un script aussi. Sans terminal, par exemple dans un script, elle est obligatoire : sinon `❌ No terminal to ask on: add --yes to confirm the restore. Nothing restored: the copy was removed.`, code de sortie `1`.

Elle n’autorise pas la suppression de sauvegardes : il faut pour cela l’option ci-dessous.

**Valeur par défaut** : désactivé : la commande demande de saisir `restore`.

### `--allow-removing-backups` {: #restore-allow }

Permet à la restauration de supprimer des sauvegardes conservées sur le serveur, si sa sauvegarde de sécurité a besoin de leur place. Elle ne compte que lorsque le contrôle constate que cette place peut être nécessaire. Sans l’option, la commande les liste et demande :

```text
⚠️  These 2 backups may be deleted (77.0 MB)
   Before it restores, LibreFolio makes a safety backup of the data of now: it may need their room.

   In /app/backend/data/prod-docker/backups:
     • 2026-10-15 09:41 UTC   46.0 MB   librefolio-backup-20261015-094100-ui-8c1f2a90
     • 2026-10-08 22:00 UTC   31.0 MB   librefolio-backup-20261008-220000-cli-41d7be03

👉 Do you need any of them? Copy them elsewhere before you answer.

   Type "delete" to allow it, or press Enter to stop here:
```

Toute autre réponse que `delete` ne restaure rien et ne supprime rien, code de sortie `1`.

`--yes` sans cette option ne supprime jamais une sauvegarde. Quand la place manque à coup sûr, elle affiche la même liste et ne restaure rien, code de sortie `1`. Quand elle risque seulement de manquer, elle le dit et la restauration continue : elle reste en attente si la place ne suffit pas.

Seules partent celles qui sont nécessaires, d’abord celles dont la base de données est endommagée, puis les plus anciennes : [Quand la sauvegarde de sécurité n’a pas la place](../backup_restore/next_start.md#safety-room).

**Valeur par défaut** : désactivé : la commande demande de saisir `delete`.

### `--password-file FILE`, `--password-stdin` {: #restore-password }

Le mot de passe d’une [archive sécurisée](secure.md#secure-password), obligatoire sans terminal.

**Valeur par défaut** : demandé au terminal.

### `--instance-key-file FILE` {: #restore-instance-key }

La clé d’instance d’une autre installation : [La clé d’une autre installation](instance_key.md#backup-restore-instance-key).

**Valeur par défaut** : aucune.

### `--identity-file FILE` {: #restore-identity }

La clé privée d’une [archive scellée](sealed.md#backup-sealed).

**Valeur par défaut** : aucune.

---

## 🔄 Ce que fait ce démarrage {: #restore-next-start }

```mermaid
stateDiagram-v2
    state "Annulée" as RolledBack
    [*] --> Checked: backup restore
    Checked --> [*]: not confirmed, copy removed
    Checked --> Waiting: restore, LibreFolio redémarre
    Waiting --> [*]: backup pending --cancel
    Waiting --> Replaced: démarrage de tout le serveur, après sa sauvegarde de sécurité
    Replaced --> Completed: le premier démarrage se termine
    Replaced --> RolledBack: le premier démarrage échoue
    RolledBack --> [*]: data as before
    Completed --> [*]
```

Tant que le premier démarrage sur les données restaurées n’est pas terminé, les données d’avant attendent dans une sauvegarde de sécurité, faite par le démarrage avant qu’il supprime quoi que ce soit : c’est pourquoi un démarrage qui échoue peut toujours revenir en arrière.

1. 🛑 **Uniquement un démarrage de tout le serveur.** Chaque processus serveur détient un verrou sur le répertoire de données du début de son démarrage jusqu’à sa sortie. Un démarrage qui le trouve détenu par un autre processus laisse la restauration en attente (`server_running`) : redémarrez tout le serveur, jamais un seul worker.
    - L’autre processus est un worker qu’uvicorn relance à côté de ses frères, avec `--workers`, ou un second serveur sur le même répertoire.
    - Un démarrage qui trouve la restauration appliquée par un autre serveur encore en cours, ou par un autre démarrage, s’arrête au lieu de servir des données dont la restauration n’est pas terminée.
2. 🛟 **La sauvegarde de sécurité.** Une sauvegarde des données telles qu’elles sont, dans `backups/` (**Avant une restauration** dans la liste, `pre-restore` dans le nom de son dossier), sans mot de passe, relue et vérifiée avant que quoi que ce soit soit supprimé.
    - Sans place pour elle sur le disque, d’anciennes sauvegardes peuvent partir, y compris celles que vous avez autorisées ; sinon la restauration attend (`no_space`) : [Quand la sauvegarde de sécurité n’a pas la place](../backup_restore/next_start.md#safety-room).
    - Un répertoire de données qui n’a jamais contenu de données n’a rien à protéger, et n’en reçoit pas.
3. 🔀 **Les données remplacées.** Les dossiers `sqlite/`, `custom-uploads/`, `broker_reports/` et `scenario_catalog/` de l’instance sont supprimés un à un et remplacés par ceux de la copie : un renommage lorsque la copie est sur le même disque, sinon une copie écrite et synchronisée sur le disque d’abord, puis renommée.
4. 🔒 **Ce qui reste.** `secrets/`, `logs/`, `scheduler_state.json` et `backups/` ne sont pas touchés : l’instance conserve sa [clé d’instance](../configuration_secrets/instance_key.md#instance-key), ses journaux et ses archives.
5. ✅ **Le premier démarrage doit aller au bout.** Il continue, sur les données restaurées, déjà à la révision de ce LibreFolio. Une fois terminé, avant de répondre à quiconque, il met fin à toutes les sessions, révoque les liens à usage unique de la sauvegarde et supprime la sauvegarde de sécurité et la copie : la restauration est terminée.
6. ↩️ **Sinon, retour à l’état antérieur.** Si ce premier démarrage échoue (une migration, un fichier endommagé) ou est interrompu, le démarrage suivant remet les données en place depuis la sauvegarde de sécurité de lui-même, la supprime et enregistre le retour arrière avec la raison ([Suivre ou annuler une restauration](pending.md#backup-pending)). Avec Docker, le conteneur redémarre tout seul ; si rien ne redémarre le serveur, démarrez-le vous-même.

---

## 🔑 Après la restauration {: #restore-after }

- 🔑 Tout le monde se reconnecte, sur chaque appareil, avec un compte de la sauvegarde et le mot de passe d’alors. Le rapport du contrôle nomme les administrateurs de la sauvegarde.
- 🔗 Aucun lien envoyé avant la restauration ne fonctionne plus (invitations, réinitialisations de mot de passe, vérifications d’adresse e-mail), pas même ceux encore présents dans la sauvegarde : envoyez-en de nouveaux.
- 📧 Un compte que la sauvegarde contenait en attente de sa vérification d’adresse e-mail perd son lien et cesse d’attendre : la page de connexion ne lui en envoie pas d’autre et répond que le compte est désactivé. Un tel compte ne s’est jamais connecté : il ne contient aucune donnée.
- 👤 Un administrateur l’active dans [Utilisateurs et invitations](../users/accounts.md#actions), l’adresse restant non vérifiée, ou le supprime ([Supprimer un compte](../users/delete.md#delete)), afin que son propriétaire se réinscrive et reçoive un nouveau lien.
- 🆘 Si personne ne se souvient du mot de passe d’un administrateur d’alors, la personne qui gère le serveur crée un lien de réinitialisation avec [`user reset-link`](../users/command_line/reset_link.md#reset-link), ou définit un nouveau mot de passe avec `user reset`. Une fois connecté, un administrateur envoie des liens de réinitialisation aux autres depuis [Utilisateurs et invitations](../users/reset_links.md#reset-links).

---

## 💡 Bon à savoir {: #restore-good-to-know }

- 🚦 Une restauration à la fois : pendant qu’une attend ou est en cours d’application, `backup restore` s’arrête avant le contrôle avec `❌ A restore already waits for the next start: ./dev.py backup pending --cancel drops it (restore_already_pending)`, code de sortie `1`. `--dry-run` fonctionne encore.
- ❓ Elle s’arrête aussi là lorsqu’elle ne peut pas lire l’état de la restauration, car elle ne peut pas dire si une attend : `❌ The state of the restore cannot be read: <reason> (restore_state_unreadable)`, code de sortie `1`, rien n’est vérifié.
- ❌ Si la confirmation est refusée, la commande affiche une ligne avec un code, supprime la copie et sort avec `1` : `restore_stage_outdated` (LibreFolio mis à jour entre le contrôle et la confirmation), `restore_stage_expired` (question en attente depuis plus de 24 heures), `restore_already_pending` (une autre restauration confirmée entre-temps). Relancez la commande ; après `restore_stage_outdated`, vérifiez de nouveau l’archive.
- 🔗 Gardez les quatre dossiers comme de vrais dossiers du répertoire de données, ni liens ni montés séparément, ne contenant que des fichiers de LibreFolio. Un dossier qui est un lien, un lien à l’intérieur de l’un d’eux, ou un fichier de `sqlite/` qui n’est pas celui de la base ne peut pas entrer dans la sauvegarde de sécurité : le démarrage laisse les données comme elles sont et enregistre le retour arrière avec `swap_failed`.
- ⌛ `Ctrl+C` pendant que la commande attend n’annule rien, et la commande sort avec `130`. Si LibreFolio redémarre déjà, la restauration continue, et `backup pending` dit comment elle s’est terminée ; sinon rien ne redémarre, et la restauration attend le prochain démarrage.
- 💽 Le démarrage a besoin de la place de la sauvegarde de sécurité, au plus la taille de la base de données et des fichiers ; avec le dossier de travail sur un autre disque, aussi de celle des données restaurées copiées. Le contrôle bloque une restauration qui n’y tiendrait pas ([La réserve du disque](../backup_restore/space.md#disk-reserve)).
- 🗃️ Pour garder les données d’avant, faites une sauvegarde avant de confirmer : la sauvegarde de sécurité est supprimée une fois la restauration réglée.
- 🗝️ La restauration conserve la clé d’instance de cette installation. Le contrôle rechiffre avec elle les secrets enregistrés d’une archive d’une autre installation, lorsqu’il connaît leur clé :
    - l’archive la contient : une [archive sécurisée](secure.md#backup-secure), avec une clé générée par LibreFolio ;
    - vous la fournissez avec `--instance-key-file` ([La clé d’instance d’une autre installation](instance_key.md#backup-restore-instance-key)).
- 🔢 Sinon, ils ne peuvent pas être lus ici : le rapport les compte, pour les saisir de nouveau après la restauration, sauf si vous remettez d’abord la clé de cette installation ([Secrets enregistrés et clé d’instance](../configuration_secrets/plugin_settings.md#plugin-secrets)). Voir « La clé d’instance n’est que dans une archive sécurisée » dans [Vérifier une archive](inspect.md#check-an-archive).
