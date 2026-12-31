# ✉️ Renvoyer le lien du propriétaire {: #owner-link }

```bash
pipenv run ./dev.py user owner-link
```

Sur une instance `managed`, le propriétaire reçoit deux liens uniquement par e-mail : celui qui confirme une nouvelle adresse après un changement de `LIBREFOLIO_ADMIN_EMAIL`, et celui pour choisir un mot de passe après une restauration qui a fermé le sien. Si cet e-mail n’est pas parti, ou si le lien a expiré, cette commande en envoie un nouveau, sans redémarrage.

1. Lisez dans le journal pourquoi l’e-mail n’est pas parti : `The instance owner's link was not sent`, avec un `reason`.
2. Réparez l’e-mail ([Configuration de l’e-mail](../../configuration/email.md)).
3. Lancez la commande.

- ⏱️ Le nouveau lien fonctionne une seule fois, pendant 7 jours. Le précédent cesse de fonctionner.
- 📬 Il part à l’adresse de `LIBREFOLIO_ADMIN_EMAIL`. Si les deux liens sont en attente, c’est celui de la nouvelle adresse qui est envoyé.
- 🔒 Le lien n’est jamais affiché ni écrit dans le journal : quiconque l’ouvre peut prendre le compte du propriétaire.
- 🙋 Un lien demandé avec **Mot de passe oublié ?** ne compte pas : le propriétaire en demande un autre depuis la page de connexion.

## 📊 Ce que voit le panneau d’hébergement {: #owner-link-panel }

`GET /api/v1/panel/status` donne l’état du lien dans `owner_link`, ou `null` lorsqu’aucun lien n’est en attente.

- **`null` après une restauration ne signifie pas que le propriétaire a retrouvé son accès.** Une demande **Mot de passe oublié ?**, faite par quiconque connaît l’adresse du propriétaire, annule le lien de la restauration, expiré ou non. `owner_link` ne montre jamais le lien de cette demande.
- **Une restauration qui garde [le mot de passe de la sauvegarde](../../backup_restore/restore_app.md#restore-owner) n’envoie aucun lien** : `owner_link` vaut `null`, et cette commande répond `no_pending_link`.
- **Si l’e-mail de cette demande ne part pas, son lien est annulé aussi.** Le propriétaire n’a ni lien ni mot de passe, et cette commande répond `no_pending_link`. Une fois l’e-mail rétabli, le propriétaire utilise de nouveau **Mot de passe oublié ?**.

??? info "`sent` vaut `false`, mais l’e-mail est parti"

    Un lien créé avant LibreFolio 1.5 n’a aucune trace de son e-mail : `sent` reste à `false` jusqu’à ce que le lien soit utilisé ou remplacé. Cette commande le remplace.

### 📬 Le propriétaire a-t-il confirmé l’adresse ? {: #owner-email-confirmed }

Dans la même réponse, `owner_email_confirmed` dit si le propriétaire lit la boîte de `LIBREFOLIO_ADMIN_EMAIL` :

| Valeur | Signification |
| --- | --- |
| `true` | Il a utilisé un lien envoyé par e-mail à cette adresse : la confirmation d’une nouvelle adresse, le lien de mot de passe d’une restauration, ou celui demandé avec **Mot de passe oublié ?** |
| `false` | L’adresse est demandée, ou est déjà la sienne, mais il n’a utilisé aucun lien de ce type |
| `null` | On ne peut rien dire : l’adresse n’a jamais changé et il n’a utilisé aucun lien de ce type, personne n’est enregistré comme propriétaire, ou les données restaurées attendent encore leur propriétaire |

- **Seul compte un lien que LibreFolio envoie par e-mail pour cette adresse.** Un lien affiché en ligne de commande, ou créé par un administrateur, ne change pas la réponse.
- **Un lien demandé avec Mot de passe oublié ? compte une fois utilisé.** Le demander ne suffit pas : quiconque connaît l’adresse peut le faire.
- **Une nouvelle valeur de `LIBREFOLIO_ADMIN_EMAIL` repart de `false`**, même si le propriétaire avait déjà confirmé cette adresse par le passé.
- **Après une restauration qui rend le compte au propriétaire, la valeur est `false`**, même s’il avait confirmé l’adresse avant la sauvegarde. Elle devient `true` quand il ouvre le lien qu’il a reçu, ou un lien demandé avec **Mot de passe oublié ?**.
- **Un propriétaire qui a gardé le mot de passe de la sauvegarde n’a reçu aucun lien** : la réponse reste `false` jusqu’à ce qu’il utilise **Mot de passe oublié ?**.
- **Une restauration depuis le panneau d’hébergement qui laisse au propriétaire son mot de passe laisse aussi la réponse qu’avait la sauvegarde.** Elle n’envoie aucun nouveau lien.

??? info "Une adresse confirmée avant LibreFolio 1.5"

    Un lien créé avant LibreFolio 1.5 n’a aucune trace de son e-mail. Une adresse confirmée avec un tel lien donne `null`.

## 🤖 La réponse pour un script {: #owner-link-json }

La commande écrit une ligne JSON sur stdout. Tout le reste, lignes de journal comprises, va sur stderr.

```json
{"owner_link":"sent"}
{"owner_link":"not_sent","reason":"email_off"}
```

Le code de sortie dit ce qu’est devenu le lien précédent :

| Sortie | Le lien précédent | `reason` |
| --- | --- | --- |
| `0` | Remplacé : le nouveau a été envoyé par e-mail | aucun |
| `1` | Inconnu : une erreur inattendue, avec son type sur stderr | `internal_error` |
| `2` | Intact : une erreur d’utilisation | aucune ligne n’est écrite |
| `3` | Intact : rien à envoyer, ou l’e-mail ne peut pas partir | `not_managed`, `no_owner`, `no_pending_link`, `instance_blocked`, `email_off`, `no_public_url`, `rate_limited` |
| `5` | Annulé, et le nouveau n’est pas parti : corrigez la cause et relancez la commande | `smtp_refused`, `recipient_refused`, `rate_limited` |

| `reason` | Que faire |
| --- | --- |
| `not_managed` | Rien : la commande est réservée aux instances `managed` (`LIBREFOLIO_PROFILE`) |
| `no_owner` | Aucun compte n’est enregistré comme propriétaire : désignez-en un avec [`user reassign-owner`](reassign_owner.md#reassign-owner) |
| `no_pending_link` | Rien n’attend le propriétaire. De même lorsqu’un autre compte a déjà la nouvelle adresse : libérez-la, puis redémarrez |
| `instance_blocked` | L’hébergeur bloque l’instance : relancez la commande une fois qu’elle est débloquée |
| `email_off` | L’e-mail est désactivé, ou sa configuration est inutilisable |
| `no_public_url` | `LIBREFOLIO_PUBLIC_URL` est absente ou inutilisable |
| `rate_limited` | La limite horaire d’e-mails est atteinte : réessayez plus tard |
| `smtp_refused` | Le serveur SMTP est injoignable, ou a refusé l’e-mail : la ligne de journal `Email not sent` dit pourquoi |
| `recipient_refused` | Le serveur SMTP a refusé l’adresse du propriétaire : vérifiez `LIBREFOLIO_ADMIN_EMAIL` |
