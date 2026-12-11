# 📤 Erreurs d'envoi {: #sending-errors }

L'e-mail de test, dans **Paramètres › Administration › Email**, indique pourquoi il n'est pas parti.
La réponse exacte du serveur se trouve dans le journal ([Ce que dit le journal](logs.md#logs)).

Un e-mail franchit ces étapes, et la première qui échoue donne le code :

```mermaid
flowchart LR
    C["Connexion<br>CONNECTION_FAILED"] --> T["Chiffrement<br>TLS_FAILED"]
    T --> A["Identification<br>AUTH_FAILED"]
    A --> S["Expéditeur<br>SENDER_REFUSED"]
    S --> R["Destinataire<br>RECIPIENT_REFUSED"]
    R --> M["Message<br>SEND_FAILED"]
```

Le code dit donc aussi jusqu'où LibreFolio est allé : avec `TLS_FAILED`, le serveur a été atteint. `TIMEOUT` peut survenir à n'importe quelle étape.

| Ce que vous voyez (e-mail de test) | Code | Pourquoi | Que faire — où |
| --- | --- | --- | --- |
| LibreFolio ne peut pas joindre le serveur SMTP… | `CONNECTION_FAILED` | Nom de serveur, port ou pare-feu. Le nom est résolu depuis l'endroit où LibreFolio s'exécute : dans un conteneur, `localhost` désigne le conteneur lui-même | **`.env`** : `LIBREFOLIO_SMTP_HOST`, `LIBREFOLIO_SMTP_PORT`. **Réseau** : un pare-feu qui refuse la connexion. |
| La connexion sécurisée a échoué… | `TLS_FAILED` | Le mode et le port ne vont pas ensemble ; avec `starttls`, le serveur ne propose pas le chiffrement ; certificat non valide ou non émis pour le nom dans `LIBREFOLIO_SMTP_HOST` (auto-signé, ou une IP au lieu du nom, échoue) | **`.env`** : `starttls` avec 587, `tls` avec 465 ; dans `LIBREFOLIO_SMTP_HOST`, le nom du certificat. **Serveur SMTP** : un certificat valide. |
| Le serveur SMTP a refusé l'authentification… | `AUTH_FAILED` | Utilisateur ou mot de passe incorrect. Un serveur qui ne demande pas d'authentification refuse celle-ci | **`.env`** : utilisateur et mot de passe ; avec un fournisseur, un mot de passe d'application. Serveur sans authentification : supprimez les deux. |
| Le serveur SMTP a refusé l'adresse de l'expéditeur… | `SENDER_REFUSED` | Le serveur n'accepte que les adresses avec lesquelles votre compte peut envoyer. Sans utilisateur, il peut quand même exiger une authentification | **`.env`** : dans `LIBREFOLIO_SMTP_FROM`, l'une de ces adresses, ou ajoutez l'authentification. |
| Le serveur SMTP a refusé votre adresse. | `RECIPIENT_REFUSED` | L'e-mail de votre compte. Sans authentification, un serveur peut refuser de relayer vers d'autres domaines : la réponse dans le journal le dit | **Interface** : votre adresse dans [Profil](../../user/settings/profile/index.md). **Serveur SMTP** : le relais. |
| Le serveur SMTP n'a pas répondu à temps. | `TIMEOUT` | Au-delà des 20 secondes que LibreFolio attend à chaque étape : un pare-feu qui abandonne la connexion sans la refuser, ou `starttls` sur le port 465 | **`.env`** : la paire mode/port. **Réseau** : le pare-feu. |
| Le serveur SMTP n'a pas pris le message. | `SEND_FAILED` | Le serveur a refusé le message lui-même. Les lettres non ASCII avant le `@`, comme `zoë@example.com`, nécessitent SMTPUTF8 : sans cela, l'e-mail ne quitte jamais LibreFolio et le journal signale `SMTPNotSupportedError` | **Journal** : la réponse du serveur en dit la raison. **Serveur SMTP** : SMTPUTF8, ou une adresse ASCII. |
| La limite horaire de … e-mails est atteinte… (état), ou La limite horaire d'e-mails est atteinte : réessayez dans … min. (test) | `EMAIL_RATE_LIMITED` | Le maximum horaire est atteint | Attendez le nombre de minutes indiqué. Pour une limite plus élevée, **`.env`** : augmentez `LIBREFOLIO_SMTP_MAX_PER_HOUR` et redémarrez. |
| L'e-mail est désactivé ou ne fonctionne pas sur cette instance. | `EMAIL_UNAVAILABLE` | La configuration a changé depuis que vous avez chargé l'onglet, par exemple après un redémarrage | **Interface** : rechargez l'onglet : il affiche l'état et son problème. |
| L'adresse de votre compte n'est pas une adresse e-mail valide. | `EMAIL_RECIPIENT_INVALID` | L'e-mail de votre compte | **Interface** : corrigez-la dans [Profil](../../user/settings/profile/index.md). |
| L'e-mail de test n'a pas pu être envoyé. | — | Aucune réponse connue, par exemple une erreur réseau | Rechargez la page et consultez le **journal**. |
| E-mail de test envoyé à votre adresse…, mais rien n'arrive | — | Le serveur a accepté : à partir de là, la livraison lui incombe. Un expéditeur sur un domaine qui n'autorise pas ce serveur peut être rejeté ou finir dans le spam en chemin | Dossier spam, puis les **journaux du serveur ou du fournisseur**. |

**L'état de l'e-mail n'a pas pu être lu.** : l'onglet n'a pas atteint le serveur. Rechargez ; si le problème persiste, consultez le journal.

**Envoyer par e-mail**, dans les boîtes de dialogue d'invitation et de réinitialisation, indique pourquoi un lien n'est pas parti :

| Ce que vous voyez (boîte de dialogue) | Code | Pourquoi | Que faire — où |
| --- | --- | --- | --- |
| L'e-mail est désactivé ou ne fonctionne pas sur cette instance. | `EMAIL_UNAVAILABLE` | La configuration a changé depuis que vous avez ouvert la boîte de dialogue, par exemple après un redémarrage | **Interface** : [Paramètres › Administration › Email](../email/email_tab.md#email-tab). |
| Les e-mails ne peuvent pas contenir de liens : LIBREFOLIO_PUBLIC_URL n'est pas défini, ou ne peut pas servir de début à un lien. | `EMAIL_LINKS_UNAVAILABLE` | Le début des liens manque | **`.env`** : définissez `LIBREFOLIO_PUBLIC_URL`, puis redémarrez ([E-mails avec un lien](../email_flows/public_url.md#public-url)). |
| Ce lien ne fonctionne plus : créez-en un nouveau. | `EMAIL_LINK_INVALID` | Lien expiré, utilisé ou révoqué | **Interface** : créez un nouveau lien et envoyez celui-là. |
| Le compte n'est pas actif : activez-le avant de lui envoyer un lien de réinitialisation. | `EMAIL_ACCOUNT_INACTIVE` | Compte désactivé | **Interface** : **Réactiver** dans [Utilisateurs et invitations](../users/accounts.md#actions) ; ou **ligne de commande** : `user activate` ([CLI](../cli_tools/index.md)). Envoyez ensuite le lien à nouveau. |
| Saisissez l'adresse à laquelle envoyer l'invitation. | `EMAIL_RECIPIENT_REQUIRED` | L'invitation ne contient aucune adresse | **Interface** : saisissez-en une dans **Envoyer à**. |
| Ce n'est pas une adresse e-mail valide. | `EMAIL_RECIPIENT_INVALID` | Adresse invalide. Pour une réinitialisation, c'est celle du compte | **Interface** : corrigez **Envoyer à**. Pour la réinitialisation, copiez plutôt le lien. |
| La limite horaire d'e-mails est atteinte : réessayez dans … min. | `EMAIL_RATE_LIMITED` | Le maximum horaire est atteint | Attendez le nombre de minutes indiqué. Pour une limite plus élevée, **`.env`** : augmentez `LIBREFOLIO_SMTP_MAX_PER_HOUR` et redémarrez. |
| Le serveur SMTP a refusé l'adresse du destinataire. | `RECIPIENT_REFUSED` | L'adresse à laquelle le lien est envoyé : **Envoyer à** pour une invitation, l'e-mail du compte pour une réinitialisation. Sans authentification, un serveur peut refuser de relayer vers d'autres domaines | **Interface** : l'adresse. **Journal** : la réponse du serveur. **Serveur SMTP** : le relais. |
| Les autres messages de l'e-mail de test | `CONNECTION_FAILED`, `TLS_FAILED`, `AUTH_FAILED`, … | Comme dans le tableau ci-dessus | Comme dans le tableau ci-dessus. |
| L'e-mail n'a pas pu être envoyé. | — | Aucune réponse connue, par exemple une erreur réseau | Rechargez la page et consultez le **journal**. |

`EMAIL_RECIPIENT_NOT_ALLOWED` (une autre adresse pour un lien de réinitialisation) ne vient que de l'API : la boîte de dialogue ne le renvoie jamais.
