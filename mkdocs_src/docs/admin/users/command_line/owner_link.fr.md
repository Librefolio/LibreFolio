# ✉️ Renvoyer le lien du propriétaire {: #owner-link }

```bash
pipenv run ./dev.py user owner-link
```

Sur une instance `managed`, le propriétaire reçoit deux liens uniquement par e-mail : celui qui confirme une nouvelle adresse après un changement de `LIBREFOLIO_ADMIN_EMAIL`, et celui pour choisir un mot de passe après une restauration. Si cet e-mail n’est pas parti, ou si le lien a expiré, cette commande en envoie un nouveau, sans redémarrage.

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
- **Si l’e-mail de cette demande ne part pas, son lien est annulé aussi.** Le propriétaire n’a ni lien ni mot de passe, et cette commande répond `no_pending_link`. Une fois l’e-mail rétabli, le propriétaire utilise de nouveau **Mot de passe oublié ?**.

??? info "`sent` vaut `false`, mais l’e-mail est parti"

    Un lien créé avant LibreFolio 1.5 n’a aucune trace de son e-mail : `sent` reste à `false` jusqu’à ce que le lien soit utilisé ou remplacé. Cette commande le remplace.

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
