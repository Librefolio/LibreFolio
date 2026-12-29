# 🤖 Pour les scripts : --json et --recover {: #backup-pending-json }

Un script, ou une machine qui accède au serveur via `ssh`, lit l’état avec `--json` et agit avec `--recover CHOICE` : rien n’est demandé au terminal, et les codes de sortie sont fixes. Seul `new_owner` pose une question, sauf avec `--yes`.

**La ligne JSON.** Avec `--json`, `backup pending` écrit exactement une ligne sur stdout : un objet JSON, puis un saut de ligne, sans couleur. Tout le reste, y compris les lignes de journal de LibreFolio, va sur stderr. Elle sort avec `0` chaque fois que la ligne est affichée : un état illisible est un état, pas une erreur.

| Clé | Valeur |
| --- | --- |
| `state` | `none`, `pending`, `in_progress`, `committed`, `rolled_back` ou `unreadable` |
| `reason` | La raison du retour arrière d’un état `rolled_back` (`first_start_failed`, `swap_interrupted`, `swap_failed`, `stage_missing`, `stage_expired`, `allowed_backups_not_enough`), `owner_assignment` pour un état `committed` dont le compte du propriétaire a échoué, ou `io`, `not_a_file`, `invalid` pour un état `unreadable` ; `null` sinon |
| `waiting` | Pourquoi un démarrage n’a pas appliqué une restauration en attente : `backup_running`, `other_data_directory`, `server_running`, `instance_blocked`, `no_space` (pas de place pour la sauvegarde de sécurité), ou `null` |
| `backup_created_at` | Quand la sauvegarde de la restauration a été créée, sous la forme `2026-10-23T03:00:12Z` (UTC) ; `null` sans état, ou avec un état illisible |
| `safety_copy` | `{"present": true, "at": "<date>Z"}` tant que la sauvegarde de sécurité de cette restauration même est conservée, `at` étant le moment où elle a été faite ; sinon `{"present": false, "at": null}`. Avec `unreadable`, `false` signifie que ce n’est pas connu : lisez `newest_safety_backup` |
| `choices` | Les mots que `--recover` accepte maintenant, dans le tableau ci-dessous |
| `space` | Avec `"waiting":"no_space"`, ce dont la restauration a besoin maintenant, dans le tableau ci-dessous ; `null` sinon, et lorsqu’il ne peut pas être mesuré |
| `newest_safety_backup` | La sauvegarde de sécurité la plus récente dans `backups/`, de n’importe quelle restauration et quel que soit `state` : `{"present": true, "at": "<date>Z"}`, ou `{"present": false, "at": null}` lorsqu’il n’y en a aucune. `"present": null` signifie que ce n’est pas connu : quelque chose dans `backups/` n’a pas pu être lu, et le reste n’en contient aucune |
| `previous_moves_data` | Si `--recover previous` déplace des données : toujours `false` |
| `owner_refusal` | Sur une instance gérée, pourquoi le propriétaire n’a pas de compte après une restauration terminée, dans le tableau ci-dessous ; `null` sinon, et lorsqu’on ne le sait pas |
| `owner_changed` | Si une commande a donné la place du propriétaire à un compte autre que celui choisi lors de la restauration, pendant que la restauration attendait son propriétaire ou avec `new_owner` : `true` ou `false` ; `null` lorsqu’on ne le sait pas. Cela ne signifie pas que le propriétaire a le compte : pour cela, `reason` et `owner_refusal` sont tous deux `null` |

**`space`.** Un objet avec trois clés : `remedy`, dans le tableau ci-dessous ; `missing_bytes`, combien libérer pour que le prochain démarrage applique la restauration sans autre autorisation, `0` avec `restart` ; `backups`, combien de sauvegardes conservées l’autorisation permet à la restauration de supprimer, ou lui permettrait.

| `remedy` | Cela signifie | Que faire |
| --- | --- | --- |
| `allow_removing_backups` | Supprimer des sauvegardes conservées ferait de la place, et personne ne l’a autorisé | `backup pending --allow-removing-backups`, ou libérez de l’espace et redémarrez |
| `free_space` | Même cela ne suffirait pas | Libérez `missing_bytes`, puis redémarrez |
| `restart` | Il y a de la place maintenant, ou ce qui peut partir suffit | Redémarrez LibreFolio |

Après un `--recover`, la ligne décrit l’état **après cette commande** et ajoute `recover`, avec `{"choice": "<word>", "done": true}` ou `false`, et, avec un code de sortie autre que `0`, `error`, le mot du tableau des codes de sortie.

**`owner_refusal`.** Un seul mot. Avec `no_account`, LibreFolio sert ; avec tout autre mot, il ne sert aucune donnée tant que le propriétaire n’a pas de compte.

| `owner_refusal` | Cela signifie | Que faire |
| --- | --- | --- |
| `email_taken` | Un autre compte a l’adresse de `LIBREFOLIO_ADMIN_EMAIL`, ou l’a comme nom d’utilisateur | [`user reassign-owner`](../users/command_line/reassign_owner.md#reassign-owner) avec ce compte, ou libérez l’adresse avec [`user set-email`](../users/command_line/set_email.md#set-email), puis `--recover owner` |
| `user_not_found` | Le compte choisi lors de la restauration n’existe plus | Ce que propose `choices`. `owner` : le compte qui a l’adresse du propriétaire prend sa place. `new_owner` : personne ne l’a, créez donc [un compte pour le propriétaire](pending.md#pending-new-owner), ou utilisez [`user reassign-owner`](../users/command_line/reassign_owner.md#reassign-owner) avec un autre |
| `not_managed` | L’instance n’a plus le profil `managed` | Définissez de nouveau `LIBREFOLIO_PROFILE=managed`, puis `--recover owner` |
| `owner_email_not_set` | `LIBREFOLIO_ADMIN_EMAIL` n’est pas définie | Définissez-la, puis `--recover owner` |
| `pending` | Le prochain démarrage attribue le compte | Redémarrez LibreFolio |
| `no_account` | Personne n’est enregistré comme propriétaire pour l’instant | `new_owner` lorsque `choices` le propose, ou [`user reassign-owner`](../users/command_line/reassign_owner.md#reassign-owner) |
| `unknown` | Un refus que cette version ne sait pas nommer | `backup pending` en affiche le code |

**`owner_link`.** Un `--recover owner` ou `new_owner` qui donne un compte au propriétaire ajoute aussi cette clé, avec le code de sortie `0` :

- `sent` : le lien pour choisir le mot de passe a été envoyé par e-mail ;
- `not_sent` : aucun e-mail n’a pu être envoyé. Réparez l’e-mail, puis envoyez un nouveau lien avec [`user owner-link`](../users/command_line/owner_link.md#owner-link).

La clé est absente lorsque le compte est configuré au prochain démarrage, et lorsque la récupération échoue.

| `state` | Cela signifie | `choices` |
| --- | --- | --- |
| `none` | Aucune restauration confirmée, ou la dernière annulée | aucun |
| `pending` | Une restauration attend le prochain démarrage | `cancel` |
| `in_progress` | Un démarrage l’applique, ou l’a appliquée et ne l’a pas encore terminée | aucun |
| `committed` | La dernière restauration est terminée | aucun, ou `owner` lorsque l’attribution du compte du propriétaire a échoué (`reason` vaut alors `owner_assignment`). `new_owner`, toujours seul, lorsque personne ne peut être repris pour le propriétaire : après un tel échec, ou avec `owner_refusal` `no_account` et `reason` `null` |
| `rolled_back` | La dernière restauration a été annulée, avec sa `reason` | aucun |
| `unreadable` | L’état ne peut pas être lu : [Un état de restauration illisible](pending.md#backup-pending-unreadable) | `previous` |

**Une seconde restauration, confirmée alors que le propriétaire de la première n’a pas de compte.** Une instance fermée pour son propriétaire reste fermée jusqu’à ce que la seconde soit terminée, et `choices` ne contient que `cancel` : annulez-la pour donner d’abord un compte au propriétaire.

Une fois annulée, par vous ou par un démarrage, la ligne redevient celle de la première restauration, jamais `rolled_back`, sauf si un disque plein a empêché de l’écrire : elle reste alors `rolled_back` jusqu’au démarrage suivant. `backup pending` sans `--json` dit aussi pourquoi un démarrage l’a annulée.

En attendant, une instance fermée pour le propriétaire de la première reste fermée jusqu’à ce qu’il ait son compte, quoi que dise cette ligne : `GET /api/v1/system/instance` répond avec `restore_interrupted_reason` `owner_assignment`.

```json
{"state":"unreadable","reason":"invalid","waiting":null,"backup_created_at":null,"safety_copy":{"present":false,"at":null},"choices":["previous"],"space":null,"newest_safety_backup":{"present":true,"at":"2026-10-22T21:41:12Z"},"previous_moves_data":false,"owner_refusal":null,"owner_changed":null}
{"state":"pending","reason":null,"waiting":"server_running","backup_created_at":"2026-10-22T21:30:05Z","safety_copy":{"present":false,"at":null},"choices":["cancel"],"space":null,"newest_safety_backup":{"present":false,"at":null},"previous_moves_data":false,"owner_refusal":null,"owner_changed":false}
{"state":"pending","reason":null,"waiting":"no_space","backup_created_at":"2026-10-22T21:30:05Z","safety_copy":{"present":false,"at":null},"choices":["cancel"],"space":{"remedy":"allow_removing_backups","missing_bytes":220623667,"backups":4},"newest_safety_backup":{"present":false,"at":null},"previous_moves_data":false,"owner_refusal":null,"owner_changed":false}
{"state":"committed","reason":"owner_assignment","waiting":null,"backup_created_at":"2026-10-22T21:30:05Z","safety_copy":{"present":false,"at":null},"choices":["owner"],"space":null,"newest_safety_backup":{"present":false,"at":null},"previous_moves_data":false,"owner_refusal":"email_taken","owner_changed":false}
{"state":"committed","reason":"owner_assignment","waiting":null,"backup_created_at":"2026-10-22T21:30:05Z","safety_copy":{"present":false,"at":null},"choices":["new_owner"],"space":null,"newest_safety_backup":{"present":false,"at":null},"previous_moves_data":false,"owner_refusal":"user_not_found","owner_changed":false}
```

La ligne ne contient jamais de nom d’utilisateur, d’adresse e-mail, de chemin ni d’identifiant : qui a confirmé, le répertoire de données et la copie vérifiée n’y figurent pas.

**Les codes de sortie.** Identiques avec ou sans `--json` :

- `--recover previous` met l’état de côté lorsqu’il ne peut pas être lu, avec LibreFolio arrêté : aucune donnée n’est déplacée ;
- `--recover cancel` annule la restauration en attente, avec sa copie vérifiée ;
- `--recover owner`, après une restauration terminée dont le compte du propriétaire a échoué, efface l’erreur et réessaie immédiatement lorsqu’aucun serveur ne sert le répertoire de données (sinon au démarrage suivant), et sort avec `5` s’il échoue de nouveau (`owner_assignment_failed`). Si le compte choisi lors de la restauration n’existe plus, il prend celui qui a l’adresse de `LIBREFOLIO_ADMIN_EMAIL` ;
- `--recover new_owner --yes` crée aussitôt [un compte pour le propriétaire](pending.md#pending-new-owner), qu’un serveur tourne ou non, et ne dit le nom de personne. Une instance fermée sert de nouveau dès que vous la redémarrez.

| Sortie | Quand | `error` dans la ligne |
| --- | --- | --- |
| `0` | Fait : l’état a été mis de côté, la restauration en attente a été annulée, ou le propriétaire a un compte (ou le reçoit au démarrage suivant) | aucun |
| `2` | Une erreur d’utilisation : `--recover` sans choix, `--recover` avec `--cancel`, ou `--json` avec `--cancel` (utilisez `--recover cancel`) ou avec `--allow-removing-backups` ; `new_owner` sans `--yes`, avec `--json` ou sans terminal ; `--yes` sans `new_owner` | aucun : la ligne n’est pas écrite, rien n’est lu |
| `3` | Rien à récupérer : aucun état de restauration, ou le choix a déjà été effectué | `nothing_to_recover` |
| `4` | Le choix n’est pas valide dans cet état, par exemple `previous` alors que l’état peut être lu, `cancel` alors qu’il ne peut pas l’être, ou un mot qui n’est pas un choix : rien ne change | `choice_not_valid` |
| `5` | Elle a échoué : LibreFolio tourne sur ce répertoire de données (`restore_in_use`), une version antérieure a laissé des données dans `.restore/previous/` et rien n’a été touché (`restore_apply_failed` : [que faire](../configuration_security/shutdown.md#exit-78)), la restauration ne peut pas être annulée (`failed`), un autre processus est en train de configurer le compte du propriétaire (`restore_in_use`), ou le compte du propriétaire a été refusé (`owner_assignment_failed`) : rien n’est annoncé comme fait. Avec un répertoire de données manquant, `5` aussi, mais aucune ligne : stdout vide, stderr en explique la raison | `restore_in_use`, `restore_apply_failed`, `owner_assignment_failed` ou `failed` |

Relancé, un choix ne change rien : le second `--recover previous` ne trouve aucun état illisible, ne change rien et sort avec `3` ; de même pour un second `--recover cancel`. Un script peut répéter `previous` ou `cancel` jusqu’à lire `0` ou `3`.

Lorsque la restauration annulée était confirmée par-dessus une autre dont le propriétaire n’a pas de compte, un second `cancel` sort avec `4` : la ligne dit `committed`, et plus rien n’attend.

Un second `owner` ou `new_owner` sort avec `4` : deux exécutions ne créent jamais deux comptes. Après une exécution interrompue, relisez la ligne et faites ce que dit `choices`. Le propriétaire a son compte lorsque `reason` et `owner_refusal` valent tous deux `null`.

Un script qui lit l’état et récupère, sur un serveur où LibreFolio est arrêté :

```bash
state=$(pipenv run ./dev.py backup pending --json 2>/dev/null)

if [ "$(echo "$state" | jq -r '.choices | index("previous") != null')" = "true" ]; then
    pipenv run ./dev.py backup pending --recover previous --json 2>/dev/null
    case $? in
        0|3) echo "the state was set aside" ;;
        5)   echo "failed: stop LibreFolio, read the log" >&2; exit 1 ;;
    esac
fi
```
