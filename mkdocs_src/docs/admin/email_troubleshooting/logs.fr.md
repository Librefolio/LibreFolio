# 📜 Ce que dit le journal {: #logs }

**Où le lire :**

| Installation | Commande ou fichier |
| --- | --- |
| Docker | `docker compose logs librefolio` |
| Sur l'hôte | `logs/librefolio.log` dans le dossier de données ([Structure du système de fichiers](../filesystem.md)) ; le serveur l'affiche aussi dans la console |

À chaque démarrage, juste après `Starting LibreFolio`, le serveur vérifie la configuration, e-mail compris ([Contrôles au démarrage](../configuration_security/startup_checks.md#startup-checks)). Aucun de ces contrôles n'empêche le démarrage :

- une configuration inutilisable : les deux premières lignes ci-dessous ;
- `none` vers un serveur hors de votre réseau local : une ligne ;
- `LIBREFOLIO_PUBLIC_URL` manquant ou invalide : une ligne.

Les trois mêmes contrôles se trouvent dans **Paramètres › Administration › Sécurité**, relus lorsque vous le demandez ; un constat renvoie à l'[onglet Email](../email/email_tab.md#email-tab) (voir « Sécurité » dans [Paramètres globaux](../settings/security_tab.md)).

**Démarrage et envoi**

| Le journal indique | Niveau | Quand |
| --- | --- | --- |
| `Email configuration cannot be used: email stays off` | `error` | Une variable ne peut pas être utilisée. Une fois par processus serveur, au démarrage, avec `variable`, `problem` (le code) et `reason` : la règle qu'elle enfreint, ou pourquoi le fichier de mot de passe ne peut pas être lu. |
| `LIBREFOLIO_SMTP_… cannot be used (SMTP_…): email stays off until it is fixed` | `error` | Au démarrage, après la ligne ci-dessus, avec `check` défini sur `email.smtp` : les contrôles au démarrage signalent le même problème. |
| `LIBREFOLIO_SMTP_TLS=none with …: emails, their links and the SMTP password travel unencrypted; use starttls or tls` | `warning` | Au démarrage, avec `check` défini sur `email.smtp_encryption` : `none` vers un serveur hors de votre réseau local, que la ligne nomme ([Notes de sécurité](security.md#security)). |
| `LIBREFOLIO_PUBLIC_URL is not set: emails work, but none with a link (forgotten password, invitation, reset) can go out` | `info` | Au démarrage, avec `check` défini sur `email.links` : l'e-mail fonctionne, mais `LIBREFOLIO_PUBLIC_URL` n'est pas défini ([E-mails avec un lien](../email_flows/public_url.md#public-url)). |
| `LIBREFOLIO_PUBLIC_URL cannot start a link (it needs http:// or https:// and a host, with no user name, password, ? or #): no email with a link (forgotten password, invitation, reset) can go out` | `warning` | Au démarrage, avec `check` défini sur `email.links` : l'e-mail fonctionne, mais la variable ne peut pas servir de début à un lien ([E-mails avec un lien](../email_flows/public_url.md#public-url)). |
| `Email sent` | `info` | Le serveur a accepté un e-mail ; `kind` indique lequel : `test`, `invite`, `password_reset`, `email_verification`, `admin_setup` (le lien de configuration de l'administrateur initial), `email_changed`, `email_change_confirmation` (la nouvelle adresse du propriétaire), `email_change_request` (un changement demandé depuis Profil : la confirmation et l'avis), `instance_restored` (au propriétaire d'une instance gérée qui [a gardé le mot de passe de la sauvegarde](../backup_restore/restore_app.md#restore-owner)) ou, avec un [fournisseur de connexion](../configuration_accounts/sso.md#sso), `provider_sign_in` et `no_way_in` (les réponses à un mot de passe oublié), `provider_linked` (un compte a été associé) et `provider_email_changed` (l'adresse a changé là-bas). |
| `Email not sent` | `warning` | Le serveur a refusé l'e-mail ou n'a pas répondu : `code`, comme dans [Erreurs d'envoi](sending.md#sending-errors), et `detail`, la réponse propre au serveur, l'indice le plus précis. |
| `Email not sent: the hourly limit of the instance is reached` | `warning` | La limite horaire a bloqué un e-mail ; `retry_after` est en secondes. |
| `Test email sent by an administrator` | `info` | Un e-mail de test est parti, avec `admin_id` et `language`. |
| `Link emailed by an administrator` | `info` | Un administrateur a envoyé un lien par e-mail : `admin_id`, `purpose` (`invite` ou `password_reset`), `token_id`, le `user_id` du compte pour un lien de réinitialisation, et `language`. |

**Mots de passe oubliés**

| Le journal indique | Niveau | Quand |
| --- | --- | --- |
| `Forgotten password: reset link emailed` | `info` | Un lien de réinitialisation est parti : `user_id`, `token_id` et `language`. |
| `Forgotten password: no active account matches, nothing sent` | `info` | Aucun compte actif ne correspond à ce nom d'utilisateur ou à cette adresse e-mail. Ce qui a été saisi n'est jamais journalisé. |
| `Forgotten password: the account had a reset link moments ago, nothing sent` | `info` | Les limites du compte : un lien de réinitialisation il y a moins de 5 minutes, ou 3 dans la dernière heure ; avec `user_id`. |
| `Forgotten password: an administrator's reset link is still live, nothing sent` | `info` | Une demande n'annule jamais un lien donné par un administrateur ; avec `user_id`. |
| `Forgotten password: the hourly limit of the instance is reached, nothing sent` | `warning` | La limite horaire a été atteinte après la réponse ; avec `user_id`. |
| `Forgotten password: the mailbox had reset emails moments ago, nothing sent` | `info` | Cette boîte aux lettres avait déjà reçu 3 e-mails de réinitialisation dans la dernière heure, y compris ceux qui ne sont pas partis ; avec `user_id`. |
| `Forgotten password: another request won the race, nothing sent` | `info` | Deux demandes pour le compte au même moment : l'autre envoie l'e-mail ; avec `user_id`. |
| `Forgotten password: the client address had its emails moments ago, nothing sent` | `info` | L'adresse du client a épuisé ses `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` e-mails (20 par défaut) dans l'heure ; le lien qui vient d'être créé est abandonné ; avec `user_id`. |
| `Forgotten password: the account cannot use a password here, told to use the sign-in provider` | `info` | Pas de lien de réinitialisation : l'e-mail dit de se connecter depuis le [fournisseur](../configuration_accounts/sso.md#sso) ; avec `user_id` et `language`. |
| `Forgotten password: the account has no way in, told to ask an administrator` | `info` | Le compte n'a ni mot de passe ni association au fournisseur : l'e-mail dit à qui demander ; avec `user_id` et `language`. |
| `Forgotten password: the account cannot use a password here, nothing sent` | `info` | Le compte a un mot de passe [fermé](../configuration_accounts/password_login.md#password-login) et aucune association au fournisseur ; avec `user_id`. |
| `Forgotten password: no email sent` | `warning` | L'e-mail ou `LIBREFOLIO_PUBLIC_URL` a cessé de fonctionner après la réponse, ou l'e-mail a été refusé : `reason` et `code` indiquent lequel. Le lien créé est révoqué. |
| `Forgotten password: the request failed` | `error` | Une erreur inattendue, avec son type dans `error` et rien de plus : aucun détail de la demande n'atteint le journal. |

Chaque lien de réinitialisation laisse aussi une ligne `Password reset link created`, avec `user_id`, `token_id` et, si un administrateur l'a créé, `created_by_user_id`.

**Vérification de l'e-mail**

| Le journal indique | Niveau | Quand |
| --- | --- | --- |
| `Registration waits for email verification` | `info` | Un nouveau compte attend son lien ; avec `user_id`. La ligne `User registered` de la même inscription a `waits_for_email` défini sur true. |
| `Verification email held: address limit or instance budget reached` | `info` | L'adresse avait déjà reçu ses `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` e-mails (20 par défaut) dans l'heure, ou la limite horaire de l'instance est épuisée : le compte attend sans son e-mail, et la page de connexion l'indique à son propriétaire ; avec `user_id`. |
| `Verification link emailed` | `info` | Un lien de vérification est parti : `user_id`, `token_id` et `language`. |
| `Verification email: not sent` | `warning` | L'e-mail d'une inscription n'est pas parti : `reason` et `code` en disent la raison. La page avait annoncé que l'e-mail était en route : seule cette ligne dit qu'il n'est pas parti. Le compte attend toujours ; le propriétaire peut redemander le lien. |
| `Email verified by the sign-in provider` | `info` | Un compte qui attendait son lien est entré depuis le [fournisseur](../configuration_accounts/sso.md#sso), qui avait déjà vérifié l'adresse ; avec `user_id`. |
| `Verification email: the account no longer waits, nothing sent` | `info` | Un administrateur a activé, désactivé ou supprimé le compte avant que l'e-mail ne parte ; avec `user_id`. |
| `Verification email: the request failed` | `error` | Une erreur inattendue, avec son type dans `error` et le `user_id`, rien de plus. |
| `Login refused: email not verified` | `info` | Un compte en attente s'est connecté avec le bon mot de passe ; avec `user_id`. |
| `Verification resend refused: wrong credentials` | `warning` | Demande d'un nouveau lien de vérification avec un mot de passe erroné, ou pour un compte qui n'existe pas. Ni ce qui a été saisi ni l'adresse ne sont journalisés. |
| `Email verified` | `info` | Le propriétaire a confirmé sur la page du lien : le compte est actif ; `user_id` et `token_id`. |
| `Email verification refused: the link's email did not go out` | `info` | Confirmation avec un lien dont l'e-mail a été compté par LibreFolio comme non envoyé : le compte attend toujours, et **Renvoyer le lien** fonctionne. |
| `Email verification refused: the link was sent to another address` | `info` | L'adresse du compte a changé après l'envoi du lien : ce lien cesse de fonctionner. |

**Changement d'adresse e-mail**

| Le journal indique | Niveau | Quand |
| --- | --- | --- |
| `The instance owner's link was not sent: repair the email and run user owner-link` | `warning` | Sur une instance gérée, le lien pour la nouvelle adresse du propriétaire, ou pour son mot de passe après une restauration, n'est pas parti : `reason` dit pourquoi ([Renvoyer le lien du propriétaire](../users/command_line/owner_link.md#owner-link)). Le lien n'est pas dans la ligne. |
| `Notice of the restore emailed to the instance owner` | `info` | Sur une instance gérée, le propriétaire [a gardé le mot de passe de la sauvegarde](../backup_restore/restore_app.md#restore-owner) : l'e-mail qui le dit est parti. Avec `user_id`. |
| `The notice of the restore was not sent to the instance owner` | `warning` | Cet e-mail n'est pas parti : `reason` et `code` disent pourquoi. La restauration est faite, et le mot de passe fonctionne. |
| `Email change notice sent to the previous address` | `info` | L'avis est parti à l'ancienne adresse. La ligne contient `user_id` et `language`, aucune des deux adresses. |
| `Email change notice sent to the new address` | `info` | La confirmation est partie à la nouvelle adresse. La ligne contient `user_id` et `language`, aucune des deux adresses. |
| `Email change notice: email is off, nothing sent` | `info` | L'e-mail est désactivé : rien à envoyer, rien d'anormal. |
| `Email change notice: past its limits, nothing sent` | `info` | Le compte avait déjà eu 3 changements avec e-mails dans l'heure : le changement est passé, ses deux e-mails non. Avec `user_id`. |
| `Email change notice: the previous mailbox is past its limit, not sent there` | `info` | L'ancienne boîte aux lettres avait déjà reçu 3 de ces e-mails dans l'heure : l'avis n'est pas parti, la confirmation à la nouvelle adresse le peut encore. Avec `user_id`. |
| `Email change notice: the new mailbox is past its limit, not sent there` | `info` | Idem, pour la nouvelle boîte aux lettres et sa confirmation. Avec `user_id`. |
| `Email change notice: the account no longer exists, nothing sent` | `info` | Le compte a été supprimé avant que l'e-mail ne parte. |
| `Email change notice: not sent` | `warning` | L'e-mail est configuré mais ne peut pas être utilisé maintenant, la limite horaire est atteinte, une adresse n'est pas une adresse simple, ou l'envoi a échoué : `reason` et `code` indiquent de quoi il s'agit, et `recipient` (`previous` ou `new`) lequel des deux e-mails est concerné, si c'est l'un des deux. |
| `Email change notice: the request failed` | `error` | Une erreur inattendue, avec son type dans `error` et le `user_id`, rien de plus. |

**Compte associé au fournisseur de connexion**

L'avis qui dit à un compte qu'il a été associé au [fournisseur](../configuration_accounts/sso.md#sso). L'association reste, quoi qu'il arrive à son e-mail.

| Le journal indique | Niveau | Quand |
| --- | --- | --- |
| `Link notice sent` | `info` | L'avis est parti ; avec `user_id` et `language`. |
| `Link notice: email is off, nothing sent` | `info` | L'e-mail est désactivé : rien à envoyer, rien d'anormal. |
| `Link notice: the account no longer exists, nothing sent` | `info` | Le compte a été supprimé avant l'envoi de l'e-mail. |
| `Link notice: the mailbox is past its limit, nothing sent` | `info` | La boîte a déjà reçu ses e-mails de l'heure ; avec `user_id`. |
| `Link notice: not sent` | `warning` | L'e-mail ne peut pas être utilisé en ce moment, ou l'envoi a échoué : `reason` et `code` disent lequel. |
| `Link notice: the request failed` | `error` | Une erreur inattendue, avec son type dans `error` et le `user_id`, rien de plus. |

Aucune de ces lignes ne contient :

- le mot de passe SMTP, le contenu d'un e-mail, un lien ou sa partie secrète ;
- ce que quelqu'un a saisi pour demander un lien de réinitialisation ou de vérification ;
- l'adresse complète du destinataire : seulement son domaine, dans `recipient_domain`.

La réponse du serveur est également masquée, car elle cite souvent l'adresse refusée : `550 5.1.1 <***@example.com>: Recipient address rejected`.
Les lignes d'un changement d'e-mail ne nomment ni l'ancienne adresse ni la nouvelle.
